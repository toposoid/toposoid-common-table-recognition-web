'''
  Copyright (C) 2025  Linked Ideal LLC.[https://linked-ideal.com/]
 
  This program is free software: you can redistribute it and/or modify
  it under the terms of the GNU Affero General Public License as
  published by the Free Software Foundation, version 3.
 
  This program is distributed in the hope that it will be useful,
  but WITHOUT ANY WARRANTY; without even the implied warranty of
  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
  GNU Affero General Public License for more details.
 
  You should have received a copy of the GNU Affero General Public License
  along with this program.  If not, see <http://www.gnu.org/licenses/>.
'''
from fastapi import FastAPI, Header
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware
from typing import Optional
#import yaml
import traceback
from middleware import ErrorHandlingMiddleware
from ToposoidCommon.model import TransversalState, StatusInfo, SingleTable, FeatureVector
from tfm_embeddings import TabularEmbedder
import pandas as pd
import os
import ToposoidCommon as tc
import requests
import csv
import io
import magic

LOG = tc.LogUtils(__name__)

embedder = TabularEmbedder(os.environ["TOPOSOID_TABLE_RECOGNITION_MODEL"])

app = FastAPI(
    title="toposoid-common-table-recognition-web",
    version="0.7-SNAPSHOT"
)
app.add_middleware(ErrorHandlingMiddleware)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.post("/getFeatureVector")
def getFeatureVector(input:SingleTable, X_TOPOSOID_TRANSVERSAL_STATE: Optional[str] = Header(None, convert_underscores=False)):
    transversalState = TransversalState.parse_raw(X_TOPOSOID_TRANSVERSAL_STATE.replace("'", "\""))
    try:  

        requestHeaders = {'X_TOPOSOID_TRANSVERSAL_STATE': str(jsonable_encoder(transversalState))}  
        response = requests.get(input.url, headers=requestHeaders, stream=True)

        #Excelかテキストかそれ以外かを見分ける
        mime = magic.from_buffer(response.content, mime=True)

        if mime == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet':
            if len(input.skipRowList) == 0:
                if input.sheetNameForExcel == "":
                    df = pd.read_excel(io.BytesIO(response.content), skiprows=input.skipHeaderRows, header=range(input.multiHeaderRowsForExcel)) 
                else:
                    df = pd.read_excel(io.BytesIO(response.content), skiprows=input.skipHeaderRows, header=list(range(input.multiHeaderRowsForExcel)), sheet_name=input.sheetNameForExcel) 
            else:
                if input.sheetNameForExcel == "":
                    df = pd.read_excel(io.BytesIO(response.content), skiprows=input.skipRowList, header=range(input.multiHeaderRowsForExcel)) 
                else:
                    df = pd.read_excel(io.BytesIO(response.content), skiprows=input.skipRowList, header=range(input.multiHeaderRowsForExcel), sheet_name=input.sheetNameForExcel) 
        elif mime.startswith('text/'):            
            max_length = 0
            is_variable = False
            foundFirstLine = False
            
            reader = csv.reader(io.StringIO(response.text))            
            for i, row in enumerate(reader):
                if len(input.skipRowList) == 0:
                    if i < input.skipHeaderRows:
                        continue
                else:
                    if i + 1 in input.skipRowList:continue
                if foundFirstLine and not is_variable and max_length != len(row):
                    is_variable = True
                max_length = max(max_length, len(row))
                foundFirstLine = True
            
            col_names = list(range(max_length))
            if is_variable:
                if len(input.skipRowList) == 0:
                    df = pd.read_csv(io.BytesIO(response.content), skiprows=input.skipHeaderRows, header=None, names=col_names) 
                else:
                    df = pd.read_csv(io.BytesIO(response.content), skiprows=input.skipRowList, header=None, names=col_names) 
            else:
                #ヘッダを認識させられる時は、そうする。
                if len(input.skipRowList) == 0:
                    df = pd.read_csv(io.BytesIO(response.content), skiprows=input.skipHeaderRows)   
                else:
                    df = pd.read_csv(io.BytesIO(response.content), skiprows=input.skipRowList)   
        else:
            raise Exception(f"Excluded MIME TYPE{mime}")


        X = df.astype(str).to_numpy() 
        #データをフィッティングさせてから変換（transform）        
        embedder.fit(X, y=None)
        #教師なしのテーブル比較、または目的変数(y)がない場合は y=None を指定します
        embeddings = embedder.transform(X)
        #CLSトークンのみを抽出
        vector = embeddings.mean(axis=0).reshape(1, -1)  
        LOG.info(str(vector[0]), transversalState)              
        response = JSONResponse(content=jsonable_encoder(FeatureVector(vector=vector[0].tolist())))
        LOG.info("Table vector encoding completed.", transversalState)
        return response
    except Exception as e:
        LOG.error(traceback.format_exc(), transversalState)
        return JSONResponse(content=jsonable_encoder(StatusInfo(status="ERROR", message=traceback.format_exc())), status_code=500)

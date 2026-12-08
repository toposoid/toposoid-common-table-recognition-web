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
import traceback
#from middleware import ErrorHandlingMiddleware
from ToposoidCommon.model import TransversalState, StatusInfo, SingleTable, FeatureVector
from tfm_embeddings import TabularEmbedder
import pandas as pd
import os
import ToposoidCommon as tc
import requests
import csv
import io
import magic
from ToposoidCommon.ErrorHandlingMiddleware import ErrorHandlingMiddleware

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
        if input.url.endswith(".tsv"):            
            response = requests.get(".".join(input.url.split(".")[:-1]) + ".parquet", headers=requestHeaders, stream=True)
            if response.status_code == 200:
                LOG.warning("The Parquet file was found.", transversalState)
                df = pd.read_parquet(io.BytesIO(response.content))
            else:                
                df = getGeneralFile(input.url, requestHeaders)
        else:
            LOG.warning("The TSV file was not found.", transversalState)
            df = getGeneralFile(input.url, requestHeaders)

        #X = df.astype(str).to_numpy() 
        X = df
        #データをフィッティングさせてから変換（transform）        
        embedder.fit(X, y=None)
        #教師なしのテーブル比較、または目的変数(y)がない場合は y=None を指定します
        embeddings = embedder.transform(X)
        #CLSトークンのみを抽出
        vector = embeddings.mean(axis=0).reshape(1, -1)  
        #LOG.info(str(vector[0]), transversalState)              
        response = JSONResponse(content=jsonable_encoder(FeatureVector(vector=vector[0].tolist())))
        LOG.info("Table vector encoding completed.", transversalState)
        return response
    except Exception as e:
        LOG.error(traceback.format_exc(), transversalState)
        return JSONResponse(content=jsonable_encoder(StatusInfo(status="ERROR", message=traceback.format_exc())), status_code=500)


def getGeneralFile(url, requestHeaders):
    response = requests.get(url, headers=requestHeaders, stream=True)
    #Excelかテキストかそれ以外かを見分ける
    mime = magic.from_buffer(response.content, mime=True)
    if mime in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
        #df = pd.read_excel(io.BytesIO(response.content)) 
        df = pd.read_excel(io.BytesIO(response.content), header=None)
        df = df.fillna("").astype(str)
    elif mime.startswith('text/'):            
        try:
            #区切り文字は自動認識させる
            df = pd.read_csv(io.BytesIO(response.content), sep=None, engine='python')                   
        except:
            #区切り文字は自動認識が失敗したら下記を試みる。
            #df = pd.read_csv(io.BytesIO(response.content))   
            rows = [line.split("\t") for line in response.text.splitlines()]
            df = pd.DataFrame(rows).fillna("")                
    else:
        raise Exception(f"Excluded MIME TYPE{mime}")
    return df

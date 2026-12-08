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
from fastapi.testclient import TestClient
from api import app
from ToposoidCommon.model import KeyValueStoreInfo, TransversalState, FeatureVector, SingleTable
from fastapi.encoders import jsonable_encoder
import urllib.request
import tempfile
from charset_normalizer import from_bytes
import io
from sklearn.metrics.pairwise import cosine_similarity
import requests
import shutil
import pandas as pd
import ToposoidCommon as tc
IN_MEMORY_DB_UTILS =  tc.InMemoryDbUtils()
RSA_UTILS = tc.RsaUtils()

class TestToposoidCommonTableRecognitionWeb(object):

  #This is a unit test module
  client = TestClient(app)
  apiToken = "hauApeYNdWgUg4Td0mT38d/TKx1hWX2QdbRc2kXPRi7iYIW9X+SmhnmivFuiPsLNOzaeIDPCpopZaMQE8JCkAA=="
  transversalStateOnInitialState = TransversalState(userId="ossuser", username="guest", roleId=0, csrfToken = RSA_UTILS.encrypt("ossuser"+apiToken))
  transversalState = TransversalState(userId="ossuser", username="guest", roleId=0, csrfToken = apiToken)
  transversalStateStr = str(jsonable_encoder(transversalState))

  @classmethod
  def setup_class(cls):    
      IN_MEMORY_DB_UTILS.getData(KeyValueStoreInfo(identifier=cls.transversalState.userId, key="TOPOSOID_API_TOKEN", value=""), cls.transversalStateOnInitialState)

  @classmethod
  def teardown_class(cls):    
      IN_MEMORY_DB_UTILS.removeData(KeyValueStoreInfo(identifier=cls.transversalState.userId, key="TOPOSOID_API_TOKEN", value=""), cls.transversalState)


  def saveDecodedCsvFile(self, url, filename):
    with urllib.request.urlopen(url) as response:
      data = response.read() # バイト列の取得

    # 2. tempfile で一時ファイルを作成し、読み込む
    with tempfile.NamedTemporaryFile(delete=True) as tmp:
        # バイト列をファイルに書き込む
      tmp.write(data)    
      # 読み込みのためにファイルポインタを先頭に戻す
      tmp.seek(0)    
      # 一時ファイルの中身を読み込む
      content = tmp.read()
      res = from_bytes(
          content
      )    
    byte_stream = io.BytesIO(content)
    text_stream = io.TextIOWrapper(byte_stream, encoding=res.best().encoding if res.best() is not None else 'utf-8', errors='ignore')
    with open(filename, 'w', encoding='utf-8') as f:
      f.write(text_stream.read().replace(",", "\t") )


  def convertExcel2TsvAndParquet(self, url, filename):
    df = pd.read_excel(url)
    for col in df.columns:
      if df[col].dtype == 'object':
          df[col] = df[col].astype(str)
    df.to_csv(filename + ".tsv", index = False, sep='\t', header=False, encoding="utf-8")
    df.to_parquet(filename + ".parquet", engine="pyarrow")


  def test_getFeatureVectorForText(self):
      
    url1 = 'https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040292480&fileKind=1'
    url2 = 'https://www.e-stat.go.jp/stat-search/file-download?statInfId=000031524030&fileKind=1'  

    self.saveDecodedCsvFile(url1, "testdata/test1.tsv")
    self.saveDecodedCsvFile(url2, "testdata/test2.tsv")

    singleTable1 =SingleTable(url="http://localhost:8000/test1.tsv")    
    response1 = self.client.post("/getFeatureVector",
                        headers={"Content-Type": "application/json", "X_TOPOSOID_TRANSVERSAL_STATE": self.transversalStateStr},
                        json=jsonable_encoder(singleTable1))

    assert response1.status_code == 200  
    featureVector1 = FeatureVector.parse_obj(response1.json())    

    singleTable2 =SingleTable(url="http://localhost:8000/test2.tsv")    
    response2 = self.client.post("/getFeatureVector",
                        headers={"Content-Type": "application/json", "X_TOPOSOID_TRANSVERSAL_STATE": self.transversalStateStr},
                        json=jsonable_encoder(singleTable2))

    assert response2.status_code == 200  
    featureVector2 = FeatureVector.parse_obj(response2.json())    

    similarity_score = cosine_similarity([featureVector1.vector], [featureVector2.vector])
    assert(similarity_score[0][0] > 0.68)

    #correctVector = [-0.22424233,1.3386751,0.77820134,1.1967686,-0.11388621,0.79351366,-0.54508126,-0.06841063,0.16456862,-0.1278885,0.09773362,3.368977,0.5530106,0.5691436,0.13319747,-0.31480342,-0.24146846,0.12025599,0.2849696,-0.20319186,0.00940145,0.0215064,0.00733087,-1.190556,0.23170844,-0.04601078,0.66919166,0.46566412,-0.07598198,0.05568139,-1.2459637,-0.6131154,-1.2740667,-0.74863124,0.55178183,-0.6712687,0.28401828,-2.0939627,-0.5335738,1.3189659,0.35546744,-0.28459913,-0.0621764,1.0104481,-0.41105756,0.17290069,-0.06921541,-0.29949445,0.4927222,1.4481531,-0.36368483,0.15588368,-0.10121012,-1.3108394,-0.5247155,0.08628888,-0.8701378,-0.22284994,0.0585636,0.2360557,-0.63704383,-1.945085,-0.24437222,-1.3570123,-0.62801486,0.5677679,0.49390018,0.9557444,-0.20530322,0.71277666,-3.2052047,0.04731699,0.10332195,-0.13156806,-0.0902392,-0.01173044,0.0902267,0.48340157,0.01514643,0.67281127,0.24727866,1.2173692,0.2328433,-0.3743111,-0.07995524,0.90556043,1.5765942,-0.22123475,-0.29639795,-0.06468333,-0.21653676,-0.22011454,0.33158138,-0.0772332,0.57749456,0.14695455,1.0938003,0.64706916,-0.82559574,-0.4597461,-0.40765494,-0.02078515,0.24240044,-1.0874246,0.4519627,0.1601617,1.2283103,-0.18886381,0.10614509,0.1012934,0.911364,-0.17961618,-1.4012063,-0.27198538,0.06597353,-0.76667017,0.30912736,1.3067094,-0.2375986,-0.2402508,0.18982862,0.13563024,-2.2741947,0.0479631,-0.08430415,-0.26102465,0.19046588,-1.3238014,-0.18018167,1.0581547,0.8733372,1.2769889,-0.09178954,0.38354427,-0.6962879,-0.1487678,-1.3304241,-0.4799229,0.2974765,3.7731967,1.5407022,0.51686156,-0.02054048,-0.2809955,-0.17958176,0.097034,0.37714103,-0.42186716,-0.02285438,0.08350767,0.14735135,-2.254802,0.21570663,-0.02430078,0.39241606,0.59127235,-0.18740296,-0.5505437,-0.17935333,-0.09636457,-0.5779825,-0.70661503,0.3493355,0.55218565,0.198285,-1.7124212,-0.19583607,0.26003942,-0.06306118,-0.3360761,0.9454256,1.2549328,-0.6481429,0.10884743,-0.05948119,-0.89461,0.4749629,2.6368504,-0.38343856,0.01764457,-0.8875179,-0.71932906,0.66478145,0.35844612,-0.8774585,-0.47452423,-0.10040206,1.0160818,-1.0740087,-1.4894705,-0.2498661,-1.5127599,-0.0758126,0.3179715,0.50648326,0.24096708,0.0270555,0.8760379,-2.713845,-0.0119812,0.17205155,-0.11976973,-0.06634445,0.05153608,-0.01774789,0.6060215,-0.17667949,0.1385864,0.3415704,1.1901844,0.34110337,0.41481495,-0.13722228,0.41850802,1.3505384,0.24993682,-0.05115101,-0.13669395,-0.315478,-0.03909535,0.21055874,-0.02853151,0.61884445,-0.02833577,1.1317323,0.45025682,-1.5722208,-0.72442406,-1.0182749,0.02275854,0.25777468,-1.1501644,0.15322132,0.03918893,1.504688,-0.9111157,-0.09403493,-0.27535683,1.6530087,-0.31915548,-1.4441613,-0.8242971,0.0768612,-0.49782133,0.21545322,-0.57211024,-0.03138406,-0.15775046,0.19892901,0.08015715,-1.0207218,1.9873792,-0.07202648,-0.2042425,0.4663443,-0.61632323,-0.316142,0.8247513,1.2251914,1.7075741,-0.11802275,0.51271105,0.6403488,-0.16844645,-0.7563076,-0.04073092,0.21980458,3.0604062,-0.1661244,0.60479957,0.0927088,-0.24373004,-0.28441477,-0.05480953,0.24549414,-0.70441157,0.18585417,0.4073957,0.04675921,-1.7208664,0.03358362,0.15409446,0.6197172,0.29997543,-0.0465403,-0.35410994,-0.29299548,-0.42447937,-1.4444498,-0.07699822,0.7343293,-0.5280627,0.17401886,-2.2352624,-0.4903372,0.6676941,0.08711664,-0.5795931,-0.5991259,0.658553,-0.70253587,0.09661855,-0.01252077,-0.1004247,0.22974087,0.9070976,-0.52348,0.17197327,-0.33353478,-1.130894,-1.2339557,0.07363037,-0.39655775,-0.23282112,-0.09384304,1.1498753,-0.38121283,-2.2402976,-0.35135868,-1.2131851,-0.47482178,0.76946276,0.39043862,0.65288967,-0.13227929,0.7903155,-3.193475,0.12985435,0.5452191,-0.09553806,-0.12584943,0.09641095,-0.314618,0.26123145,-0.26176,0.7693661,0.19518676,1.056178,0.20765527,0.29293612,0.7958881,0.91199446,1.1230485,0.06780729,0.53977317,0.0451104,-0.30273885,-0.38849005,0.2802833,-0.09435074,0.548509,-0.02221487,0.16514122,0.79750246,-1.4811323,-0.2688787,0.19934331,-0.05864734,0.31106925,-0.5744188,0.52984464,0.23801567,0.66958463,0.35078645,0.15827389,-0.88923,0.91078496,-0.0555197,-2.244147,-0.3538617,0.02176639,-0.65576184,-0.14720745,1.1161667,-0.21553703,-0.1683317,0.23133178,0.1509494,-1.0712634,1.2562145,-0.10184409,-0.03353424,0.32293028,-1.0308297,-0.09619794,1.019709,1.4084991,0.78199935,0.02604512,0.43058345,-1.438975,-0.30892637,-0.19363675,-0.24660207,0.11270166,4.1764245,1.7044811,0.35239533,0.25293046,-0.03540708,-0.25617406,0.02271841,0.46394095,-0.4885008,0.13595434,-0.4115106,0.121425,-2.120704,0.4430926,-0.11848595,0.41978607,0.44358233,-0.10776562,-0.31864706,-0.4551432,-0.23087367,-1.0785402,-0.9556397,0.45182195,0.6529479,0.02913499,-0.37638226,-0.33136308,0.8481755,-0.58614624,-0.40993366,1.6929513,0.78032684,-0.20994613,0.02468538,-0.01226799,-0.36269307,0.72431326,1.7902784,-0.30110028,-0.19923642,-0.03813644,-0.9697997,0.21810822,0.13055444,-0.6420507,-0.45914325,0.01907189,0.18788439,-1.6186846,-1.7613938,-0.26005334,-1.5109903,0.2738553,-0.48493677,0.1385792,0.44903877,-0.1072893,0.7467704,-2.9398978,0.06321955,-0.14472282,-0.12366968,-0.01567934,0.19804385,0.2830666,0.86276215,-0.18096454,0.2301188,0.48948056,0.66064155,0.29206407,-0.15415144,-0.79337376,0.28305355,1.292555,0.72138244,-1.3441331,-0.3589888,-0.19600983,-0.06068031,0.12763426,0.00509783,0.69867957,0.21901013,-0.30584723,0.14862528,-1.1550727,-0.59358376,-0.5606255,-0.17323054,0.01687406,-0.455961,0.5568347,-0.04073042,1.505685,-1.1765078,0.10103852,0.10163248,1.7486231,-0.21154241,-1.9539924,-0.8570135,0.19648358,-0.39979777,0.479302,0.9938268,0.10586128,-0.5581218,0.16476282,0.06548233,-1.9743631,0.13010457,0.07181457,0.38809544,0.33107126,-0.5268036]
    #x = False in list(map(lambda x: math.isclose(x[0], x[1], abs_tol=0.00001), zip(featureVector.vector, correctVector)))
    #assert not x


  def test_getFeatureVectorForExcel(self):
      
    url1 = 'https://www.e-stat.go.jp/stat-search/file-download?statInfId=000001086170&fileKind=0'
    url2 = 'https://www.e-stat.go.jp/stat-search/file-download?statInfId=000001086171&fileKind=0'  

    res1 = requests.get(url1)
    with open("testdata/test1.xlsx", 'wb') as f:   
      shutil.copyfileobj(io.BytesIO(res1.content), f)    

    res2 = requests.get(url2)
    with open("testdata/test2.xlsx", 'wb') as f:   
      shutil.copyfileobj(io.BytesIO(res2.content), f)    

    singleTable1 =SingleTable(url="http://localhost:8000/test1.xlsx")    
    response1 = self.client.post("/getFeatureVector",
                        headers={"Content-Type": "application/json", "X_TOPOSOID_TRANSVERSAL_STATE": self.transversalStateStr},
                        json=jsonable_encoder(singleTable1))

    assert response1.status_code == 200  
    featureVector1 = FeatureVector.parse_obj(response1.json())    

    singleTable2 =SingleTable(url="http://localhost:8000/test2.xlsx")    
    response2 = self.client.post("/getFeatureVector",
                        headers={"Content-Type": "application/json", "X_TOPOSOID_TRANSVERSAL_STATE": self.transversalStateStr},
                        json=jsonable_encoder(singleTable2))

    assert response2.status_code == 200  
    featureVector2 = FeatureVector.parse_obj(response2.json())    

    similarity_score = cosine_similarity([featureVector1.vector], [featureVector2.vector])
    assert(similarity_score[0][0] > 0.90)

  def test_getFeatureVectorForParquet(self):
      
    url1 = 'https://www.e-stat.go.jp/stat-search/file-download?statInfId=000001086170&fileKind=0'
    url2 = 'https://www.e-stat.go.jp/stat-search/file-download?statInfId=000001086171&fileKind=0'  

    self.convertExcel2TsvAndParquet(url1, "testdata/test3")
    self.convertExcel2TsvAndParquet(url2, "testdata/test4")

    singleTable1 =SingleTable(url="http://localhost:8000/test3.tsv")    
    response1 = self.client.post("/getFeatureVector",
                        headers={"Content-Type": "application/json", "X_TOPOSOID_TRANSVERSAL_STATE": self.transversalStateStr},
                        json=jsonable_encoder(singleTable1))

    assert response1.status_code == 200  
    featureVector1 = FeatureVector.parse_obj(response1.json())    

    singleTable2 =SingleTable(url="http://localhost:8000/test4.tsv")    
    response2 = self.client.post("/getFeatureVector",
                        headers={"Content-Type": "application/json", "X_TOPOSOID_TRANSVERSAL_STATE": self.transversalStateStr},
                        json=jsonable_encoder(singleTable2))

    assert response2.status_code == 200  
    featureVector2 = FeatureVector.parse_obj(response2.json())    

    similarity_score = cosine_similarity([featureVector1.vector], [featureVector2.vector])  
    assert(similarity_score[0][0] > 0.95)


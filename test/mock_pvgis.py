"""Servidor de prueba que imita a PVGIS con respuestas reales, ajustando ubicación y ángulos a lo pedido."""
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
F=Path(__file__).resolve().parent/'fixtures'
PV=json.load(open(F/'pvgis_pvcalc_real.json')); TMY=json.load(open(F/'pvgis_tmy_real_trimmed.json')); HZ=json.load(open(F/'pvgis_horizonte_prueba.json'))
LOG=open(sys.argv[2] if len(sys.argv)>2 else '/tmp/mock_pvgis.log','a')
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        u=urlparse(self.path); q={k:v[0] for k,v in parse_qs(u.query).items()}
        LOG.write(json.dumps({'path':u.path,'q':q})+'\n'); LOG.flush()
        if u.path.endswith('/PVcalc'):
            d=json.loads(json.dumps(PV)); i=d['inputs']
            i['location']['latitude']=float(q['lat']); i['location']['longitude']=float(q['lon'])
            fx=i['mounting_system']['fixed']
            if q.get('optimalangles')=='1': fx['slope']={'value':32,'optimal':True}; fx['azimuth']={'value':178,'optimal':True}
            else: fx['slope']={'value':float(q['angle']),'optimal':False}; fx['azimuth']={'value':float(q['aspect']),'optimal':False}
            i['pv_module']['system_loss']=float(q['loss'])
            if q.get('mountingplace')=='building':
                fx['type']='building-integrated'
                for r in d['outputs']['monthly']['fixed']: r['E_m']=round(r['E_m']*0.96,2)
            body=json.dumps(d)
        elif u.path.endswith('/tmy'):
            d=json.loads(json.dumps(TMY)); d['inputs']['location']['latitude']=float(q['lat']); d['inputs']['location']['longitude']=float(q['lon']); body=json.dumps(d)
        elif u.path.endswith('/printhorizon'):
            d=json.loads(json.dumps(HZ)); d['inputs']['location']['latitude']=float(q['lat']); d['inputs']['location']['longitude']=float(q['lon']); body=json.dumps(d)
        else:
            self.send_response(400); self.end_headers(); self.wfile.write(b'{"message":"bad","status":400}'); return
        self.send_response(200); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(body.encode())
    def log_message(self,*a): pass
HTTPServer(('127.0.0.1',int(sys.argv[1])),H).serve_forever()

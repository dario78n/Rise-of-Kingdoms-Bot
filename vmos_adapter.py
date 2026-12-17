"""Adaptador experimental RoK Farm Cloud. Python 3.10+, sin dependencias externas."""
import argparse
import getpass
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = 'https://cigckbasgeusmlmaabhc.supabase.co'
PAD = 'AC32010830774'

class VMOSDevice:
    def __init__(self, key, token):
        self.key, self.token = key, token
        self.serial = PAD

    def _post(self, path, body):
        req = Request(BASE + path, data=json.dumps(body).encode(), headers={
            'apikey': self.key, 'Authorization': 'Bearer ' + self.token,
            'Content-Type': 'application/json'}, method='POST')
        try:
            with urlopen(req, timeout=65) as response:
                return response.read(10*1024*1024+1)
        except HTTPError as exc:
            raise RuntimeError(f'Supabase devolvió HTTP {exc.code}') from None

    def screencap(self):
        data = self._post('/functions/v1/vmos-recognize', {'padCode': PAD})
        if len(data)>10*1024*1024 or not data.startswith((b'\x89PNG\r\n\x1a\n', b'\xff\xd8\xff')):
            raise RuntimeError('Captura inválida')
        return data

    def tap(self, x, y, width, height):
        if not all(type(v) is int for v in (x,y,width,height)) or not (0 <= x < width and 0 <= y < height):
            raise ValueError('Coordenadas inválidas')
        result = json.loads(self._post('/functions/v1/vmos-control', dict(padCode=PAD,x=x,y=y,width=width,height=height)))
        if not result.get('ok'):
            raise RuntimeError('Pulsación no aceptada')
        return result

    @classmethod
    def login(cls, key, email, password):
        req = Request(BASE+'/auth/v1/token?grant_type=password', data=json.dumps({'email':email,'password':password}).encode(), headers={'apikey':key,'Content-Type':'application/json'}, method='POST')
        try:
            with urlopen(req, timeout=30) as response:
                token=json.load(response)['access_token']
        except HTTPError as exc:
            raise RuntimeError(f'Inicio de sesión fallido: HTTP {exc.code}') from None
        return cls(key,token)


def main():
    parser=argparse.ArgumentParser(description='Prueba de captura VMOS, sin pulsaciones')
    parser.add_argument('--output', default='captura_vmos')
    args=parser.parse_args()
    key=os.getenv('ROK_PUBLIC_KEY') or getpass.getpass('Clave pública Supabase: ')
    if not key.startswith('sb_publishable_'):
        raise SystemExit('Usa la clave pública sb_publishable_, no una clave privada.')
    email=os.getenv('ROK_EMAIL') or input('Correo de Supabase: ')
    device=VMOSDevice.login(key,email,getpass.getpass('Contraseña de Supabase: '))
    data=device.screencap()
    path=Path(args.output+('.png' if data.startswith(b'\x89PNG') else '.jpg'))
    path.write_bytes(data)
    print('Captura recibida:',path, len(data),'bytes')

if __name__=='__main__':
    main()

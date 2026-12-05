import logging
import time
from datetime import datetime
import requests

_cache = {}
def obtener_noticias_undac(page=1, per_page=9):
    key = (page, per_page)
    cached = _cache.get(key)
    if cached and time.monotonic() - cached[0] < 300:
        return dict(cached[1])
    try:
        response = requests.get('https://undac.edu.pe/panel/noticias',
            params={'page':page, 'per_page':per_page},
            headers={'Accept':'application/json', 'X-Requested-With':'XMLHttpRequest'}, timeout=(4, 12))
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or not isinstance(data.get('data'), list):
            raise ValueError('Formato inesperado')
        result = {'data':[n for n in data['data'] if isinstance(n, dict)],
                  'total':int(data.get('total', 0)), 'last_page':max(1, int(data.get('last_page', 1))),
                  'error':False, 'stale':False}
        if len(_cache) >= 30: _cache.pop(next(iter(_cache)))
        _cache[key] = (time.monotonic(), result)
        return dict(result)
    except (requests.RequestException, ValueError, TypeError):
        logging.getLogger(__name__).warning('No fue posible consultar el servicio de noticias UNDAC')
        if cached:
            return {**cached[1], 'error':True, 'stale':True}
        return {'data':[], 'total':0, 'last_page':1, 'error':True, 'stale':False}

def formatear_fecha(fecha_str):
    if not fecha_str: return 'Fecha no disponible'
    try: return datetime.fromisoformat(fecha_str.replace('Z', '+00:00')).strftime('%d/%m/%Y')
    except (ValueError, AttributeError): return str(fecha_str)

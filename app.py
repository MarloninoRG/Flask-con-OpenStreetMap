from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/buscar', methods=['GET','POST'])
def buscar():
    if request.method == 'POST':
        lugar = request.form['lugar']
        
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": lugar,
            "format": "json",
            "limit": 1
        }
        
        headers = {
            "User-Agent": "Flask-Educational-App"
        }
        
        response = requests.get(url, params=params, headers=headers)
        data = response.json()
        
        if data:
            lat = data[0]['lat']
            lon = data[0]['lon']
            nombre = data[0]['display_name']
            
            return render_template(
                'map.html',
                lat=lat,
                lon=lon,
                nombre=nombre
            )
            
    return render_template('map.html', error=True)

@app.route('/api/servicios-cercanos', methods=['POST'])
def servicios_cercanos():
    """
    Endpoint para buscar servicios cercanos usando Overpass API
    """
    try:
        data = request.get_json()
        lat = float(data.get('lat'))
        lon = float(data.get('lon'))
        radio = int(data.get('radio', 1000))  # radio en metros, default 1km
        tipo_servicio = data.get('tipo_servicio', 'all')
        
        # URL de Overpass API
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        # Queries específicas para cada tipo de servicio
        queries = {
            'gasolineras': f"""
                [out:json];
                (
                  node["amenity"="fuel"](around:{radio},{lat},{lon});
                  way["amenity"="fuel"](around:{radio},{lat},{lon});
                );
                out center;
            """,
            'hospitales': f"""
                [out:json];
                (
                  node["amenity"="hospital"](around:{radio},{lat},{lon});
                  way["amenity"="hospital"](around:{radio},{lat},{lon});
                  node["amenity"="clinic"](around:{radio},{lat},{lon});
                  way["amenity"="clinic"](around:{radio},{lat},{lon});
                );
                out center;
            """,
            'restaurantes': f"""
                [out:json];
                (
                  node["amenity"="restaurant"](around:{radio},{lat},{lon});
                  way["amenity"="restaurant"](around:{radio},{lat},{lon});
                );
                out center;
            """,
            'farmacias': f"""
                [out:json];
                (
                  node["amenity"="pharmacy"](around:{radio},{lat},{lon});
                  way["amenity"="pharmacy"](around:{radio},{lat},{lon});
                );
                out center;
            """,
            'bancos': f"""
                [out:json];
                (
                  node["amenity"="bank"](around:{radio},{lat},{lon});
                  way["amenity"="bank"](around:{radio},{lat},{lon});
                  node["amenity"="atm"](around:{radio},{lat},{lon});
                );
                out center;
            """,
            'supermercados': f"""
                [out:json];
                (
                  node["shop"="supermarket"](around:{radio},{lat},{lon});
                  way["shop"="supermarket"](around:{radio},{lat},{lon});
                );
                out center;
            """,
            'escuelas': f"""
                [out:json];
                (
                  node["amenity"="school"](around:{radio},{lat},{lon});
                  way["amenity"="school"](around:{radio},{lat},{lon});
                );
                out center;
            """,
            'all': f"""
                [out:json];
                (
                  node["amenity"](around:{radio},{lat},{lon});
                  way["amenity"](around:{radio},{lat},{lon});
                );
                out center;
            """
        }
        
        # Seleccionar la query apropiada
        query = queries.get(tipo_servicio, queries['all'])
        
        # Hacer la petición a Overpass API
        response = requests.get(overpass_url, params={'data': query})
        
        if response.status_code == 200:
            resultado = response.json()
            
            # Procesar los resultados
            servicios = []
            for element in resultado.get('elements', []):
                servicio = {
                    'id': element.get('id'),
                    'tipo': element.get('type'),
                    'tags': element.get('tags', {}),
                }
                
                # Obtener coordenadas
                if element.get('type') == 'node':
                    servicio['lat'] = element.get('lat')
                    servicio['lon'] = element.get('lon')
                elif element.get('center'):
                    servicio['lat'] = element['center'].get('lat')
                    servicio['lon'] = element['center'].get('lon')
                else:
                    continue
                
                # Obtener nombre
                tags = element.get('tags', {})
                servicio['nombre'] = tags.get('name', 'Sin nombre')
                servicio['amenity'] = tags.get('amenity', tags.get('shop', 'N/A'))
                
                servicios.append(servicio)
            
            return jsonify({
                'success': True,
                'servicios': servicios,
                'total': len(servicios)
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Error al consultar Overpass API'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    app.run(debug=True)
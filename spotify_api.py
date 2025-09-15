import requests
import base64
import json
import time
import folium
import os

class SpotifyAPI:
    @staticmethod
    def agregar_marcador_equipo_local(mapa, nombre_dispositivo=None):
        import requests
        try:
            ip = requests.get('https://api.ipify.org').text
            resp = requests.get(f'https://ipinfo.io/{ip}/json').json()
            loc = resp.get('loc', None)
            if loc:
                lat, lon = map(float, loc.split(','))
                popup_text = f"<b>Tú estás aquí</b>"
                if nombre_dispositivo:
                    popup_text += f"<br><b>Dispositivo:</b> {nombre_dispositivo}"
                folium.Marker(
                    location=[lat, lon],
                    popup=popup_text,
                    icon=folium.Icon(color='red', icon='star')
                ).add_to(mapa)
        except Exception:
            pass
    def __init__(self, client_id, client_secret, redirect_uri):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.access_token = None
        self.token_expires = None
        self.base_url = 'https://api.spotify.com/v1/'
        self.headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }

    def get_authorization_url(self):
        scopes = "user-read-playback-state user-read-currently-playing"
        return (
            f"https://accounts.spotify.com/authorize?client_id={self.client_id}"
            f"&response_type=code&redirect_uri={self.redirect_uri}"
            f"&scope={scopes}"
        )

    def request_access_token(self, code):
        url = "https://accounts.spotify.com/api/token"
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.redirect_uri,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }
        response = requests.post(url, data=data)
        if response.status_code == 200:
            token_info = response.json()
            self.access_token = token_info["access_token"]
            self.refresh_token = token_info.get("refresh_token")
            self.token_expires = time.time() + token_info["expires_in"]
            self.headers["Authorization"] = f'Bearer {self.access_token}'
            # Guardar token y refresh token
            with open("spotify_token.json", "w") as f:
                json.dump({"access_token": self.access_token, "refresh_token": self.refresh_token}, f)
            return True
        else:
            print(f"Error obteniendo el access token: {response.status_code} - {response.text}")
            return False

    def refresh_access_token(self):
        url = "https://accounts.spotify.com/api/token"
        data = {
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }
        response = requests.post(url, data=data)
        if response.status_code == 200:
            token_info = response.json()
            self.access_token = token_info["access_token"]
            self.token_expires = time.time() + token_info["expires_in"]
            self.headers["Authorization"] = f'Bearer {self.access_token}'
            # Actualizar token en archivo
            with open("spotify_token.json", "w") as f:
                json.dump({"access_token": self.access_token, "refresh_token": self.refresh_token}, f)
            return True
        else:
            print(f"Error refrescando el access token: {response.status_code} - {response.text}")
            return False

    def get_user_id(self):
        url = f'{self.base_url}me'
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            data = response.json()
            print(f"Usuario conectado: {data.get('display_name', 'Sin nombre')} (ID: {data['id']})")
            return data['id']
        else:
            print(f'Error obteniendo el user_id: {response.status_code} - {response.text}')
            return None

    def get_devices(self):
        url = f'{self.base_url}me/player/devices'
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            devices = response.json().get('devices', [])
            for device in devices:
                print(f"Nombre: {device['name']}, Tipo: {device['type']}, ID: {device['id']}, Activo: {device['is_active']}")
            return devices
        else:
            print(f'Error obteniendo dispositivos: {response.status_code} - {response.text}')
            return []

    @staticmethod
    def mostrar_dispositivos_en_mapa(dispositivos, ubicaciones):
        # ubicaciones: dict con nombre del dispositivo como clave y (lat, lon) como valor
        mapa = folium.Map(location=[4.60971, -74.08175], zoom_start=6)  # Centro en Colombia
        nombre_conectado = None
        for device in dispositivos:
            if device.get('is_active'):
                nombre_conectado = device['name']
                break
        SpotifyAPI.agregar_marcador_equipo_local(mapa, nombre_conectado)
        for device in dispositivos:
            nombre = device['name']
            tipo = device['type']
            ubicacion = ubicaciones.get(nombre)
            if ubicacion:
                folium.Marker(
                    location=ubicacion,
                    popup=f"{nombre} ({tipo})",
                    icon=folium.Icon(color='blue', icon='info-sign')
                ).add_to(mapa)
        mapa.save('dispositivos_spotify.html')
        print('Mapa generado: dispositivos_spotify.html')
        import webbrowser
        webbrowser.open('dispositivos_spotify.html')

if __name__ == '__main__':
    client_id = '7454e299f3324d438ad7cb7ef75536f8'
    client_secret = 'beb0a80df132434ab4b13ad3748a6947'
    redirect_uri = 'http://localhost:8888/callback'
    
    token_path = "spotify_token.json"
    spotify = SpotifyAPI(client_id, client_secret, redirect_uri)
    token_data = None
    if os.path.exists(token_path):
        with open(token_path, "r") as f:
            token_data = json.load(f)
    if token_data and "access_token" in token_data:
        spotify.access_token = token_data["access_token"]
        spotify.refresh_token = token_data.get("refresh_token")
        spotify.headers["Authorization"] = f'Bearer {spotify.access_token}'
        # Si el token expiró, refrescarlo
        # (Opcional: puedes agregar verificación de expiración)
    else:
        print("Por favor, visita este enlace para autorizar la aplicación:")
        print(spotify.get_authorization_url())
        code = input("Ingresa el código de autorización aquí: ")
        ok = spotify.request_access_token(code)
        if not ok:
            exit(1)
    user_id = spotify.get_user_id()
    if not user_id:
        print("Intentando refrescar el token...")
        if hasattr(spotify, 'refresh_token') and spotify.refresh_token:
            ok = spotify.refresh_access_token()
            if ok:
                user_id = spotify.get_user_id()
    if user_id:
        print("Dispositivos conectados a tu cuenta Spotify:")
        dispositivos = spotify.get_devices()
        ubicaciones = {
            'Mi PC': (40.7128, -74.0060),        # Nueva York
            'Mi Teléfono': (34.0522, -118.2437), # Los Ángeles
            'Tablet': (51.5074, -0.1278),        # Londres
            'Smart TV': (35.6895, 139.6917),     # Tokio
            'Speaker': (-33.8688, 151.2093),     # Sídney
            'Dispositivo México': (19.4326, -99.1332), # Ciudad de México
        }
        SpotifyAPI.mostrar_dispositivos_en_mapa(dispositivos, ubicaciones)
    else:
        print("No se pudo obtener el user_id.")
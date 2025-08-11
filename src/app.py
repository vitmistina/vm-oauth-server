from flask import Flask, render_template_string, redirect, request
import requests
from dotenv import load_dotenv
import os

app = Flask(__name__)
load_dotenv()

def get_env_var(name, default=None):
    return os.getenv(name, default)

CLIENT_ID = get_env_var('CLIENT_ID')
CUSTOMER_SECRET = get_env_var('CUSTOMER_SECRET')
WBSAPI_URL = get_env_var('WBSAPI_URL')
STATE = get_env_var('STATE', 'demo')
ACCOUNT_URL = get_env_var('ACCOUNT_URL')
CALLBACK_URI = get_env_var('CALLBACK_URI')
UPSTASH_REDIS_REST_URL = get_env_var('UPSTASH_REDIS_REST_URL')
UPSTASH_REDIS_REST_TOKEN = get_env_var('UPSTASH_REDIS_REST_TOKEN')

from upstash_redis import Redis
redis = Redis(url=UPSTASH_REDIS_REST_URL, token=UPSTASH_REDIS_REST_TOKEN)

@app.route('/')
def index():
    return render_template_string('''
        <h1>OAuth Token Getter</h1>
        <form action="/strava" method="get">
            <button type="submit">Strava</button>
        </form>
        <form action="/withings" method="get">
            <button type="submit">Withings</button>
        </form>
    ''')


@app.route('/strava')
def strava():
    return "Strava OAuth flow will go here."


# Withings OAuth start
@app.route('/withings')
def withings():
    payload = {
        'response_type': 'code',
        'client_id': CLIENT_ID,
        'state': STATE,
        'scope': 'user.info,user.metrics',
        'redirect_uri': CALLBACK_URI,
        # 'mode': 'demo'  # Remove for production
    }
    r_auth = requests.get(f'{ACCOUNT_URL}/oauth2_user/authorize2', params=payload)
    return redirect(r_auth.url)

# Withings playground
@app.route('/withings/playground')
def withings_playground():
    # Get access token, expiration and refresh from localStorage
    access_token = request.args.get('access_token', '')

    # Optionally, fetch user info or device info here
    headers = {'Authorization': 'Bearer ' + access_token}
    # payload = {'action': 'getdevice'}
    # r_getdevice = requests.get(f'{WBSAPI_URL}/v2/user',
    #                            headers=headers,
    #                            params=payload).json()
    # return r_getdevice

    # startdate will be current unix timestamp minus 7 days
    import time
    startdate = int(time.time()) - (7 * 24 * 60 * 60)
    enddate = int(time.time())

    payload = {'action': 'getmeas', 'startdate': startdate, 'enddate': enddate}
    r_getmeas = requests.get(f'{WBSAPI_URL}/v2/measure',
                            headers=headers,
                            params=payload).json()
    return r_getmeas

@app.route('/withings/callback')
def withings_callback():
    code = request.args.get('code')
    state = request.args.get('state')
    token_url = f'{WBSAPI_URL}/v2/oauth2'
    payload = {
        'action': 'requesttoken',
        'grant_type': 'authorization_code',
        'client_id': CLIENT_ID,
        'client_secret': CUSTOMER_SECRET,
        'code': code,
        'redirect_uri': CALLBACK_URI
    }
    r = requests.post(token_url, json=payload)
    r_json = r.json()
    if r.status_code != 200 or r_json.get('status') != 0:
        return {
            'error': r_json.get('error', 'Unknown error'),
            'details': r_json
        }, 400
    token_info = r_json.get('body', {})
    access_token = token_info.get('access_token', '')
    refresh_token = token_info.get('refresh_token', '')
    expires_in = token_info.get('expires_in', 0)
    # Store tokens in Upstash Redis with expiration
    
    # Set access token with expiration (expires_in seconds minus 30s buffer)
    if access_token:
        redis.set("withings_access_token", access_token, ex=int(expires_in) - 30 if expires_in else None)
    # Set refresh token with expiration (1 year)
    if refresh_token:
        redis.set("withings_refresh_token", refresh_token, ex=365*24*60*60)
    return {
        "message": "Tokens stored in Redis.",
        "access_token_expires_in": expires_in,
        "refresh_token_expires_in": 365*24*60*60
    }




if __name__ == '__main__':
    app.run(debug=True)

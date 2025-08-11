# vm-oauth-server
Tool to get access and refresh tokens from Strava and Withings

# done
- Installed ngrok
- Create venv
- Create flask frontend
- at / show two buttons Strava and Withings

# todo

- implement withings call and callback to https://c927f420b263.ngrok-free.app/withings/callback
- following attributes are saved in .env file:
CLIENT_ID
CUSTOMER_SECRET
ACCOUNT_URL
WBSAPI_URL
CALLBACK_URI

# withings example from their repo
```
from flask import Flask, request, redirect
import requests
from withings_api_example import config

app = Flask(__name__)

CLIENT_ID = config.get('withings_api_example', 'client_id')
CUSTOMER_SECRET = config.get('withings_api_example', 'customer_secret')
STATE = config.get('withings_api_example', 'state')
ACCOUNT_URL = config.get('withings_api_example', 'account_withings_url')
WBSAPI_URL = config.get('withings_api_example', 'wbsapi_withings_url')
CALLBACK_URI = config.get('withings_api_example', 'callback_uri')


@app.route("/")
def get_code():
    """
    Route to get the permission from an user to take his data.
    This endpoint redirects to a Withings' login page on which
    the user has to identify and accept to share his data
    """
    payload = {'response_type': 'code',  # imposed string by the api
               'client_id': CLIENT_ID,
               'state': STATE,
               'scope': 'user.info',  # see docs for enhanced scope
               'redirect_uri': CALLBACK_URI,  # URL of this app
               'mode': 'demo'  # Use demo mode, DELETE THIS FOR REAL APP
               }

    r_auth = requests.get(f'{ACCOUNT_URL}/oauth2_user/authorize2',
                          params=payload)

    return redirect(r_auth.url)


@app.route("/get_token")
def get_token():
    """
    Callback route when the user has accepted to share his data.
    Once the auth has arrived Withings servers come back with
    an authentication code and the state code provided in the
    initial call
    """
    code = request.args.get('code')
    state = request.args.get('state')

    payload = {'grant_type': 'authorization_code',
               'client_id': CLIENT_ID,
               'client_secret': CUSTOMER_SECRET,
               'code': code,
               'redirect_uri': CALLBACK_URI
               }

    r_token = requests.post(f'{ACCOUNT_URL}/oauth2/token',
                            data=payload).json()

    access_token = r_token.get('access_token', '')

    # GET Some info with this token
    headers = {'Authorization': 'Bearer ' + access_token}
    payload = {'action': 'getdevice'}

    # List devices of returned user
    r_getdevice = requests.get(f'{WBSAPI_URL}/v2/user',
                               headers=headers,
                               params=payload).json()

    return r_getdevice
```

# more up to date info about getting access and refresh token for withings:
```
Access and refresh tokens
Now that we've obtained an authorization code, you’ll use that code to request both an access_token and a refresh_token.

The access_token is required to access all Health Data API services, it allows Withings to verify your authorization to access a member’s data. The refresh_token allows you to renew your access_token.

Token Expiration Guideline
access_token: Expires after 3 hours
refresh_token: Expires after 1 year
Old refresh_token: Expires 8 hours after new issuance or once the new access_token is used
Access Token Usage
It must be passed as a Bearer token in the Authorization header.

Example: Authorization: Bearer 05544b41da038f65e3f2d1dd15560b61d1ef3fbf

Refresh Token Usage
The refresh_token is provided along with the access_token.
It has a longer expiration time (1 year) and is used solely to request new access_tokens after they expire.
However, each time you request a new access_token, you also receive a new refresh_token.

Important: Always replace the previous refresh_token with the new one.
Failure to do so may result in losing access once the old refresh_token expires.

To request a new access_token using the refresh_token, call the requesttoken webservice.

Snippets
javascript
const axios = require('axios');
const { sign, getNonce } = require('./getnonce');  //see signature snippets
   
// Constants
const API_ENDPOINT = 'https://wbsapi.withings.net';
const OAUTH2_GRANT_TYPE_AUTHORIZATION_CODE = 'authorization_code';
const REDIRECT_URI = 'localhost:3000';
const CLIENT_ID = 'yourclientid';
const CLIENT_SECRET = 'yourclientsecret';

async function requestTokenAuthorizationCode(nonce, authorization_code) {
      const params = {
            action: 'requesttoken',
            client_id: CLIENT_ID,
            redirect_uri: REDIRECT_URI,
            code: authorization_code,
            grant_type: OAUTH2_GRANT_TYPE_AUTHORIZATION_CODE,
            nonce: nonce
      };
      params.signature = sign(params, CLIENT_SECRET);
      const { data } = await axios.post(API_ENDPOINT + 'v2/oauth2', params);
      const { userid, access_token, refresh_token, scope, expires_in, csrf_token, token_type } = data.body;
      return { userid, access_token, refresh_token, scope, expires_in, csrf_token, token_type };
}


Learn how to sign requests
To securely interact with Withings APIs, partners must sign some of their requests using HMAC SHA-256.
This ensures that requests are properly authenticated and tamper-proof.
The signature mechanism requires two distinct steps:

Obtaining a nonce (a one-time token) to ensure request uniqueness.
Signing the actual API request using the nonce and a hash-based signature.
Step 1: Obtaining a Nonce
The first step in signing a request is acquiring a nonce — a cryptographically unique value used to prevent replay attacks.
This is done by invoking the Signature v2 - Getnonce endpoint.
The nonce is a transient token, and every request requires a fresh one. The process is as follows:

Prepare the following parameters:
action: getnonce.
client_id: Your unique client identifier.
timestamp: A UNIX timestamp of the current time.
Concatenate the parameter values in the following order: action, client_id, and timestamp, separating them with commas (,).

Use the HMAC SHA-256 algorithm to hash this concatenated string.
The secret key for the HMAC function is your client secret (found in your Withings Developer Dashboard).

Send the request to the getnonce API endpoint, appending the generated hash as the signature.

Run In Postman

See the code snippet for a complete implementation example.

Step 2: Signing the Actual API Request
Once you have the nonce, you can proceed to sign the actual API request. Here’s how it works:

Generate the signature using the following parameters:
action: The specific API action you are calling.
client_id: Your unique client identifier.
nonce: The nonce obtained from Step 1.
Concatenate the sorted values (alphabetically by key name) of these parameters, separated by commas.

Compute the HMAC SHA-256 hash using your client secret as the key.

See the code snippet for an implementation example.

Snippets
Here is an example of a function that allows us to sign request and handle the timestamp (to get a nonce), or the nonce parameter to sign requests later on.

phpjavascriptpython
<?php

// Constants
define('API_ENDPOINT', 'https://wbsapi.withings.net');
define('OAUTH2_GRANT_TYPE_AUTHORIZATION_CODE', 'authorization_code');
define('REDIRECT_URI', 'localhost:3000');
define('CLIENT_ID', 'yourclientid');
define('CLIENT_SECRET', 'yourclientsecret');

// Function to generate the HMAC signature
function sign($params, $client_secret) {
    $params_to_sign = [
        'action' => $params['action'],
        'client_id' => $params['client_id']
    ];
    if (!empty($params['timestamp'])) {
        $params_to_sign['timestamp'] = $params['timestamp'];
    }
    if (!empty($params['nonce'])) {
        $params_to_sign['nonce'] = $params['nonce'];
    }
    // Sort and join values by a comma
    $sorted_values = implode(',', array_values($params_to_sign));
    // Create the HMAC signature using SHA256
    return hash_hmac('sha256', $sorted_values, $client_secret); 
}

// Function to get the nonce from the API
function getNonce($timestamp) {
    $params = [
        'action' => 'getnonce',
        'client_id' => CLIENT_ID,
        'timestamp' => $timestamp
    ];
    $params['signature'] = sign($params, CLIENT_SECRET); // Add signature

    $ch = curl_init(API_ENDPOINT . '/v2/signature');
    curl_setopt($ch, CURLOPT_POSTFIELDS, http_build_query($params));
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);

    // Execute the request and decode the JSON response
    $response = curl_exec($ch);
    curl_close($ch);

    $data = json_decode($response, true);
    return $data['body']['nonce'];
}

// Main function to get and display the nonce
function main() {
    $now = time(); // Current timestamp in Unix form
    $nonce = getNonce($now);
    echo $nonce . "\n";
}

// Run the main function
main();
```

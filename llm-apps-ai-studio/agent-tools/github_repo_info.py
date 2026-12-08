import json
import os
import re
import urllib.request
import urllib.error

TOKEN = os.environ.get('GITHUB_TOKEN', '')
API = 'https://api.github.com'


def gh(path):
    req = urllib.request.Request(f"{API}{path}", headers={
        'Authorization': f'Bearer {TOKEN}',
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'yc-function',
    })
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())


def handler(event, context):
    if not TOKEN:
        return {'statusCode': 500, 'body': 'GITHUB_TOKEN not set'}
    print(event)

    q = event.get('q', '')
    m = re.match(r'^([\w.\-]+)/([\w.\-]+)$', q)
    if not m:
        return {'statusCode': 400, 'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({'error': 'expected owner/repo'})}

    owner, repo = m.groups()
    try:
        data = gh(f'/repos/{owner}/{repo}')
        return {'statusCode': 200, 'headers': {'Content-Type': 'application/json'},
                'body': json.dumps(data, ensure_ascii=False)}
    except urllib.error.HTTPError as e:
        return {'statusCode': e.code, 'body': e.read().decode()}
    except Exception as e:
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}

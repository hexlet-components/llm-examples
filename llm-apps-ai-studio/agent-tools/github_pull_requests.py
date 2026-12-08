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
    # owner/repo/pulls — список, owner/repo/pulls/N — конкретный
    m = re.match(r'^([\w.\-]+)/([\w.\-]+)/pulls(?:/(\d+))?$', q)
    if not m:
        return {'statusCode': 400, 'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({'error': 'expected owner/repo/pulls[, /N]'})}

    owner, repo, number = m.groups()
    try:
        if number:
            data = gh(f'/repos/{owner}/{repo}/pulls/{number}')
        else:
            raw = gh(f'/repos/{owner}/{repo}/pulls?state=open&per_page=30')
            data = [{
                'number': p['number'],
                'title': p['title'],
                'user': p['user']['login'],
                'updated_at': p['updated_at'],
                'draft': p['draft'],
                'html_url': p['html_url'],
            } for p in raw]
        return {'statusCode': 200, 'headers': {'Content-Type': 'application/json'},
                'body': json.dumps(data, ensure_ascii=False)}
    except urllib.error.HTTPError as e:
        return {'statusCode': e.code, 'body': e.read().decode()}
    except Exception as e:
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}

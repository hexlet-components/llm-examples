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


def build_tree(paths):
    """Из плоского списка путей строит вложенный объект: папка — dict, файл — None."""
    root = {}
    for p in paths:
        parts = p.split('/')
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = None
    return root


def handler(event, context):
    if not TOKEN:
        return {'statusCode': 500, 'body': 'GITHUB_TOKEN not set'}
    print(event)

    q = (event.get('queryStringParameters') or {}).get('q', '')
    # owner/repo/tree — default branch, owner/repo/tree/BRANCH — конкретная ветка
    m = re.match(r'^([\w.\-]+)/([\w.\-]+)/tree(?:/([\w.\-/]+))?$', q)
    if not m:
        return {'statusCode': 400, 'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({'error': 'expected owner/repo/tree[, /BRANCH]'})}

    owner, repo, branch = m.groups()
    branch = branch or 'main'
    try:
        raw = gh(f'/repos/{owner}/{repo}/git/trees/{branch}?recursive=1')
        data = {
            'branch': branch,
            'truncated': raw.get('truncated', False),
            'tree': build_tree([t['path'] for t in raw['tree']]),
        }
        return {'statusCode': 200, 'headers': {'Content-Type': 'application/json'},
                'body': json.dumps(data, ensure_ascii=False)}
    except urllib.error.HTTPError as e:
        return {'statusCode': e.code, 'body': e.read().decode()}
    except Exception as e:
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}

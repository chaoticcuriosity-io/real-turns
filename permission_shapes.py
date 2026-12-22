"""57. Check two human-directed project exports and retain a structural projection only.

No session text, code, role content, filenames, commands or tool payloads are written.
No profile, remote code, third-party dataset software, or links from a session are used.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import PurePosixPath
import re
from urllib.parse import quote

from sources import P, get, load, save, valid

RELEASES={
    'orchestra': ('mucahitrtn/repro-agent-traces-claude-codex','cecb3bb6654e925076fc01a0a375c70149eaa311',
                  '9dde704085878a1148b880b4c7de9ca59d5f4dfc0941dd764d18171d1a99a04d',49,63012182,[1]),
    'normalized':('ayodejiades/neurips2026-repro-agent-traces','55ccf4180d56cd8e22222d940d34edb277e62ca2',
                  '6eb3596f6cb041b3995f25b34988c3b095240a883bab02a82033f610db343ee9',6,3320763,[])
}
DEST=P/'permission_shapes.json'
VERSION=1
BASE='https://huggingface.co'
# This vocabulary is fixed before access. Absent names yield no positive evidence.
# Policy/configuration and explicit decision fields are distinct, with no polarity stored.
TYPES=set("""session session_meta message user assistant tool result system summary metadata
         turn_context token_count task_started task_complete turn_aborted user_message agent_message
         thread_rolled_back history_replaced compacted compact_boundary context_compacted
         response_item event_msg function_call custom_tool_call function_call_output custom_tool_call_output
         web_search_call tool_search_call tool_search_output tool_call tool_result tool_use
         tool-call tool-result toolCall toolResult function tool_use_result
         exec_command_begin exec_command_end patch_apply_begin patch_apply_end
         shell_command mcp_tool_call_begin mcp_tool_call_end
         approval_request approval_response approval_decision permission_request permission_response
         permission_decision tool_approval tool_approval_request tool_approval_response
         exec_approval_request apply_patch_approval_request request_permissions
         request_permissions_response permissions_review decision review_decision request_approval
         request_user_input user_input elicitation_request elicitation_response
         item/commandExecution/requestApproval item/permissions/requestApproval item/fileChange/requestApproval
         execCommandApproval applyPatchApproval control_request control_response can_use_tool
         tool_permission tool_permission_request tool_permission_response
         hook_response hook_started permission_denied permission_granted
         input_text output_text text image input_image output_image reasoning thinking redacted_thinking
         encrypted_reasoning analysis""".split())
SKIP=set("reasoning thinking redacted_thinking encrypted_reasoning analysis input_text output_text text image input_image output_image".split())
IDS=set("""id call_id callId item_id itemId tool_call_id toolCallId tool_use_id toolUseId
         approval_id approvalId request_id requestId session_id sessionId thread_id threadId
         turn_id turnId uuid parentUuid parentId parent_id forked_from_id""".split())
FLAGS=set("""approval_policy approvalPolicy permissions sandbox_policy permissionMode permission_mode
           permission_mode_source permissionPromptToolName permissionPrompts permissionDenials
           approval_request approvalRequest requested_permissions isMeta isSidechain isCompactSummary
           isVisibleInTranscriptOnly isApiErrorMessage isToolResult toolUseResult
           parent_tool_use_id parentToolUseId cursor userType forked_from_id""".split())
DECISIONS=set("""decision review_decision reviewDecision approval_decision approvalDecision approved
               approval_status approvalStatus permissionDecision permission_decision behavior
               permission_response approval_response isApproved is_approved""".split())
FORMATS=('claude','codex','export')
NODES=set('payload message data event request response params tool_calls toolCalls content result'.split())
ROLES={'user','assistant','tool','system','developer','function','model'}
PRESENCE=set('content text output input arguments tool_output tool_input reasoning thinking summary timestamp'.split())


def need(x,label):
    if not x:
        raise ValueError(label)


def digest(x):
    return hashlib.sha256(x).hexdigest()


def ident(x):
    return digest(json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode())


def review(key):
    repo,rev,card,count,size,notices=RELEASES[key]
    api=BASE+'/api/datasets/'+repo
    m=json.loads(get(api+'?blobs=true'))
    need(m['id']==repo and m['sha']==rev and m['private'] is False and m['gated'] is False
         and not m.get('disabled') and m['cardData']['license']=='mit','Recheck head, rights and access')
    items=json.loads(get(api+'/discussions?status=open'))
    need(items['count']==len(notices) and sorted(x['num'] for x in items['discussions'])==notices,
         'Review removal and other community notices')
    need(digest(get(BASE+'/datasets/'+repo+'/raw/'+rev+'/README.md'))==card,'Review card and terms')
    out=[]
    for f in m['siblings']:
        name=f['rfilename']
        if not name.endswith('.jsonl'):
            continue
        need(not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts and
             '\\' not in name and not f.get('lfs') and 0<f['size']<10000000 and
             re.fullmatch('[a-f0-9]{40}',f['blobId']),'Unrecognized stream inventory')
        fmt='export' if key=='normalized' else 'codex' if 'codex' in name.lower() else 'claude'
        need(fmt=='export' or (('codex' in name.lower())!=('claude' in name.lower())),
             'Ambiguous inventory category')
        url=BASE+'/datasets/'+repo+'/resolve/'+rev+'/'+quote(name,safe='/')
        out.append(dict(key=key,fmt=fmt,sid=ident([repo,name]),size=f['size'],digest=f['blobId'],url=url))
    need(len(out)==len({x['sid'] for x in out})==count and sum(x['size'] for x in out)==size,
         'Recheck export sizes')
    return sorted(out,key=lambda row:row['sid'])


def project(obj,slot='root',depth=0):
    """Never descend into input, arguments, output text, reasoning or arbitrary nested fields."""
    z={'slot':slot}
    kind=obj.get('type',obj.get('method'))
    if isinstance(kind,str):
        z['type']=kind if kind in TYPES else 'other'
    if z.get('type') in SKIP:
        return z
    if isinstance(obj.get('role'),str):
        z['role']=obj['role'] if obj['role'] in ROLES else 'other'
    ids={k:ident(['identifier',obj[k]]) for k in sorted(IDS.intersection(obj))
         if type(obj[k]) in (int,str) and obj[k]!=''}
    if ids:
        z['ids']=ids
    for field,space in [('fields',PRESENCE),('flags',FLAGS),('judgment',DECISIONS)]:
        flags=sorted(k for k in space.intersection(obj) if obj[k] is not None)
        if flags:
            z[field]=flags
    yes=sorted(k for k in FLAGS.intersection(obj) if k.startswith('is') and obj[k] is True)
    if yes:
        z['on']=yes
    if depth<3 and z.get('type') not in {'tool_result','toolResult','tool-result','tool_use_result',
                                         'function_call_output','custom_tool_call_output'}:
        children=[]
        for key in sorted(NODES.intersection(obj)):
            sub=obj[key]
            if key=='result':
                # Recognize only decision-field presence at an RPC/result envelope.
                if isinstance(sub,dict) and DECISIONS.intersection(sub):
                    children.append(project({k:sub[k] for k in DECISIONS.intersection(sub)},key,3))
                continue
            if key=='content' and z.get('role') in ('tool','function'):
                continue
            if isinstance(sub,dict):
                children.append(project(sub,key,depth+1))
            elif isinstance(sub,list):
                children.extend(project(v,key,depth+1) for v in sub if isinstance(v,dict))
        if children:
            z['children']=children
    return z

def unique(pairs):
    result=dict(pairs)
    if len(result)!=len(pairs):
        raise ValueError('Nonunique JSON field')
    return result


def extract(f):
    data=get(f['url'])
    need(valid(data,f),'Session stream integrity mismatch')
    rows=[]
    blanks=bad=0
    for line in data.split(b'\n'):
        if not line.strip():
            blanks+=1
            continue
        try:
            obj=json.loads(line,object_pairs_hook=unique)
            need(isinstance(obj,dict),'Nondictionary record')
            rows.append(project(obj))
        except (UnicodeError,ValueError,OverflowError,RecursionError):
            bad+=1
    return dict(key=f['key'],fmt=f['fmt'],sid=f['sid'],fingerprint=digest(data),rows=[] if bad else rows,
                records=len(rows)+bad,bad=bad,blanks=blanks-int(data.endswith(b'\n')))


def flat(node):
    yield node
    for sub in node.get('children',[]):
        yield from flat(sub)


def check_node(n):
    need(n.keys()<={'slot','type','role','ids','flags','judgment','fields','on','children'} and
         n['slot'] in NODES|{'root'} and n.get('type','other') in TYPES|{'other'} and
         n.get('role','other') in ROLES|{'other'},'Unexpected field or value')
    for key,allowed in [('flags',FLAGS),('judgment',DECISIONS),('fields',PRESENCE),('on',FLAGS)]:
        need(set(n.get(key,[]))<=allowed,'Non-structural field')
    for k,v in n.get('ids',{}).items():
        need(k in IDS and re.fullmatch('[a-f0-9]{64}',v),'Bad opaque identifier')
    if n.get('type') in SKIP:
        need(n.keys()=={'slot','type'},'Payload leakage')


def validate(blob):
    need(set(blob)=={'version','streams'} and blob['version']==VERSION,'Check projection version')
    ss=blob['streams']
    for key in RELEASES:
        group=[r for r in ss if r['key']==key]
        need(len(group)==RELEASES[key][3]==len({r['sid'] for r in group}),'Check inventory')
    for r in ss:
        need(r.keys()=={'key','fmt','sid','fingerprint','rows','records','bad','blanks'}
             and r['key'] in RELEASES and r['fmt'] in FORMATS and
             ((r['fmt']=='export')==(r['key']=='normalized')) and
             all(re.fullmatch('[a-f0-9]{64}',r[f]) for f in ('sid','fingerprint')) and
             all(type(r[f])==int and r[f]>=0 for f in ('records','bad','blanks')) and
             len(r['rows'])==(0 if r['bad'] else r['records']),'Check stream projection')
        for row in r['rows']:
            need(row['slot']=='root','Missing record root')
            for node in flat(row):
                check_node(node)
    return ss


def check_inventory():
    return [f for key in RELEASES for f in review(key)]


def acquire():
    inventory=check_inventory()
    with ThreadPoolExecutor(max_workers=3) as pool:
        blob=dict(version=VERSION,streams=list(pool.map(extract,inventory)))
    need(inventory==check_inventory(),'Check source or notice changes')
    validate(blob)
    if DEST.exists():
        need(load(DEST)==blob,'Projection differs from earlier check')
    else:
        save(DEST,blob)


def describe():
    """Presence only. Counts below refer to files and JSON lines exclusively."""
    ss=validate(load(DEST))
    for fmt in FORMATS:
        group=[r for r in ss if r['fmt']==fmt]
        print(fmt,'streams',len(group),'records',sum(r['records'] for r in group),
              'bad lines',sum(r['bad'] for r in group),'omitted streams',sum(bool(r['bad']) for r in group))
        nodes=[n for r in group for row in r['rows'] for n in flat(row)]
        print('Vocabulary present')
        for name in ('slot','type','role'):
            print(name,','.join(sorted({n[name] for n in nodes if name in n})))
        for name in ('ids','flags','judgment','fields'):
            print(name,','.join(sorted({k for n in nodes for k in n.get(name,[])})))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    choice=cli.add_mutually_exclusive_group(required=True)
    for k in ('check','acquire','schema'):
        choice.add_argument('--'+k,action='store_true')
    a=cli.parse_args()
    if a.check:
        print('Eligible input files',len(check_inventory()))
    if a.acquire:
        acquire()
    if a.schema:
        describe()

"""Request-scoped official providers. Never persist user-provided API keys."""
from contextvars import ContextVar
from contextlib import contextmanager
from urllib.parse import urlsplit
import re, os

class ModelHTTPError(ValueError):
    def __init__(self, status):
        self.status = status
        self.stop_batches = status in (401, 402, 403, 429)
        super().__init__(f"模型 API 返回 HTTP {status}；请检查模型名称、密钥、余额及接口地址。")


PROVIDERS={
 'deepseek':{'label':'DeepSeek','model':'deepseek-flash','base':'https://api.deepseek.com','vision':True},
 'bailian_deepseek':{'label':'千问AI平台 DeepSeek V4.1 Flash','model':'deepseek-v4.1-flash','base':'https://cn-beijing.maas.qianwenaiapi.com/compatible-mode/v1','vision':True},
 'qwen':{'label':'Qwen（阿里云百炼）','model':'qwen3-vl-plus','base':'','vision':True},
}
REQUEST=ContextVar('mathlab_model_config',default=None)
USAGE=ContextVar('mathlab_request_usage',default=None)
def mark_attempt():
    stats=USAGE.get()
    if stats is not None:stats['requests']+=1
def record_usage(usage):
    stats=USAGE.get()
    if stats is None or not isinstance(usage,dict):return
    a,b=usage.get('prompt_tokens'),usage.get('completion_tokens')
    if type(a)is int and type(b)is int and a>=0 and b>=0:
        stats['reported_requests']+=1;stats['input_tokens']+=a;stats['output_tokens']+=b
def usage_summary():
    stats=USAGE.get()
    return dict(stats) if stats and stats['requests'] else None
def config():
    p=REQUEST.get()
    if p is not None:return p
    return {'provider':'server','base':os.getenv('MATH_API_BASE','').rstrip('/'),'key':os.getenv('MATH_API_KEY',''),'model':os.getenv('MATH_MODEL',''),'vision':os.getenv('MATH_VISION','0')=='1'}

def selected(provider,key='',base=''):
    if provider=='server':return None
    if provider=='offline':return {'provider':'offline','base':'','key':'','model':'','vision':False}
    if provider not in PROVIDERS:raise ValueError('未知模型供应商。')
    key=key.strip()
    if not key or len(key)>1024 or any(ord(c)<33 or ord(c)>126 for c in key):raise ValueError('请填写有效的 API Key（不会保存在 MathLab）。')
    spec=PROVIDERS[provider]
    if provider=='deepseek':
        if base.strip() and base.strip().rstrip('/')!=spec['base']:raise ValueError('DeepSeek 仅允许官方 API 地址。')
        base=spec['base']
    else:
        base=(base.strip() or spec['base']).rstrip('/')
        u=urlsplit(base)
        host=u.hostname or ''
        # Official DashScope legacy endpoints and current workspace endpoints only.
        qianwenhost=bool(re.fullmatch(r'(?:cn-beijing|ap-southeast-1|ap-northeast-1|us-east-1|cn-hongkong|eu-central-1)\.maas\.qianwenaiapi\.com',host)) or host=='maas.qianwenaiapi.com'
        validhost=qianwenhost or host in {'dashscope.aliyuncs.com','dashscope-intl.aliyuncs.com','cn-hongkong.dashscope.aliyuncs.com'} or bool(re.fullmatch(r'[a-z0-9][a-z0-9-]{0,80}\.(?:cn-beijing|ap-southeast-1|ap-northeast-1|us-east-1|cn-hongkong|eu-central-1)\.maas\.aliyuncs\.com',host))
        if u.scheme!='https' or not validhost or u.username or u.password or u.port is not None or u.path!='/compatible-mode/v1' or u.query or u.fragment:
            raise ValueError('请填入百炼控制台提供的官方 HTTPS Base URL（以 /compatible-mode/v1 结尾）。')
    return {'provider':provider,'base':base,'key':key,'model':spec['model'],'vision':True}

@contextmanager
def use(provider,key='',base=''):
    cfg=selected(provider,key,base)
    token=REQUEST.set(cfg)
    usage=USAGE.set({"requests":0,"reported_requests":0,"input_tokens":0,"output_tokens":0})
    try:yield
    finally:USAGE.reset(usage);REQUEST.reset(token)

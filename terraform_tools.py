"""Hands: fixed, read-only diagnostic tools for bundled training projects."""
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent / 'samples'
PROJECTS = ('security', 'validation')
COMMANDS = {
    'security': ('checkov', '-d', '.', '--framework', 'terraform', '-o', 'json', '--quiet', '--skip-download'),
    'validation': ('terraform', 'validate', '-json'),
    'lint': ('tflint', '--format=json', '--config=.tflint.hcl'),
    'format': ('terraform', 'fmt', '-check', '-diff', '-no-color'),
}


def project_path(project):
    if project not in PROJECTS:
        raise ValueError('Choose a bundled training project.')
    path = ROOT / project
    if path.is_symlink() or not path.is_dir():
        raise ValueError('Invalid training project directory.')
    return path


def run_check(project, check):
    path = project_path(project)
    if check == 'compliance':
        return tag_policy(path)
    if check not in COMMANDS:
        raise ValueError('Unknown diagnostic tool.')
    cmd = COMMANDS[check]
    if not shutil.which(cmd[0]):
        return {'tool': check, 'status': 'unavailable', 'detail': f'Install {cmd[0]} first.'}
    # No shell, arbitrary arguments, cloud credentials, or OpenAI key passed to CLI.
    env = {k: v for k, v in os.environ.items() if k in ('PATH','HOME','USERPROFILE','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LOCALAPPDATA','APPDATA')}
    env.update({'TF_IN_AUTOMATION':'1','CHECKOV_SKIP_DOWNLOAD':'true'})
    try:
        p = subprocess.run(cmd, cwd=path, env=env, capture_output=True,
                           text=True, encoding='utf-8', errors='replace', timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {'tool':check, 'status':'error', 'detail':str(e)[:500]}
    if check == 'format':
        return {'tool':check,'status':'completed' if p.returncode in (0,3) else 'error',
                'exit_code':p.returncode,'output':p.stdout[:12000],'stderr':p.stderr[:2000]}
    try:
        data = json.loads(p.stdout)
    except ValueError:
        return {'tool':check,'status':'error','exit_code':p.returncode,'detail':p.stderr[:2000] or 'No valid JSON returned.'}
    if check == 'security':
        reports = data if isinstance(data,list) else [data]
        if not reports or not all(isinstance(r,dict) and isinstance(r.get('results'),dict) for r in reports):
            return {'tool':check,'status':'error','exit_code':p.returncode,'detail':'Unexpected Checkov report format.'}
        findings = []
        errors = []
        for report in reports:
            results = report.get('results',{})
            errors.extend(results.get('parsing_errors',[]) or [])
            for item in results.get('failed_checks',[]):
                findings.append({k:item.get(k) for k in ('check_id','check_name','resource','file_path','file_line_range')})
        status = 'completed' if p.returncode in (0,1) and not errors and any('results' in r for r in reports) else 'error'
        return {'tool':check,'status':status,'exit_code':p.returncode,'findings':findings[:80], 'total_findings':len(findings),'parsing_errors':errors[:10]}
    if not isinstance(data,dict):
        return {'tool':check,'status':'error','exit_code':p.returncode,'detail':'Unexpected diagnostic JSON format.'}
    if check == 'validation':
        return {'tool':check,'status':'completed' if p.returncode in (0,1) and 'valid' in data else 'error',
                'valid':data.get('valid'),'diagnostics':data.get('diagnostics',[])[:30], 'exit_code':p.returncode}
    return {'tool':check,'status':'completed' if p.returncode in (0,2) and isinstance(data.get('issues'),list) and not data.get('errors') else 'error',
            'issues':data.get('issues',[])[:50],'errors':data.get('errors',[])[:10],'exit_code':p.returncode}


def tag_policy(path):
    """Example organization policy, not a certification or full compliance audit."""
    import hcl2
    findings = []
    checked = 0
    try:
        for file in sorted(path.glob('*.tf')):
            if file.is_symlink():
                raise ValueError('Symlinked Terraform files are not supported.')
            with file.open(encoding='utf-8') as f:
                data = hcl2.load(f)
            for block in data.get('resource',[]):
                for kind, names in block.items():
                    if kind not in ('aws_security_group','aws_s3_bucket','aws_ebs_volume'):
                        continue
                    for name, attrs in names.items():
                        checked += 1
                        tags = attrs.get('tags',{})
                        # Checkov's HCL parser represents literal maps as singleton lists.
                        if isinstance(tags, list) and len(tags) == 1 and isinstance(tags[0], dict):
                            tags = tags[0]
                        for key in ('Environment','Owner'):
                            if not isinstance(tags,dict) or not isinstance(tags.get(key),str) or not tags[key].strip() or '${' in tags[key]:
                                findings.append({'policy':'LAB-TAGS-01','resource':f'{kind}.{name}','file':file.name,'missing_or_unverified':key})
    except Exception as e:
        return {'tool':'compliance','status':'error','detail':str(e)[:500]}
    return {'tool':'compliance','status':'completed' if checked else 'not_applicable','resources_checked':checked,'findings':findings}

"""Stand-in for `pyright --outputjson FILE`, as TypeCare calls it.

TYPECARE_CHECKER picks the backend: pyright (the real one), mypy or pyrefly.
mypy and Pyrefly output is converted to Pyright's JSON shape, with Pyright's
rule names and message wording, so TypeCare's code runs unchanged.
"""
import fcntl
import json
import os
import re
import subprocess
import sys
import time

CHECKER = os.environ.get('TYPECARE_CHECKER', 'pyright')
REAL_PYRIGHT = os.environ.get('TYPECARE_REAL_PYRIGHT', 'pyright')
LOG = os.environ.get('TYPECARE_CHECKER_LOG')
NBSP = '\xa0\xa0'


def log(msg):
    if LOG:
        with open(LOG, 'a') as f:
            f.write(f'{time.strftime("%H:%M:%S")} {CHECKER} {os.getcwd()} {msg}\n')


def diag(path, line, col, end_line, end_col, severity, rule, message):
    # TypeCare reads the last double-quoted name out of attribute errors and crashes if
    # there is none, so make sure an unconverted message always has one.
    if rule == 'reportAttributeAccessIssue' and '"' not in message:
        message = message.replace('`', '"')
        if '"' not in message:
            message += ' "unknown"'
    return {
        'file': path,
        'severity': severity,
        'message': message,
        'range': {
            'start': {'line': max(line, 0), 'character': max(col, 0)},
            'end': {'line': max(end_line, 0), 'character': max(end_col, 0)},
        },
        'rule': rule,
    }


# Pyright's wording for the rules TypeCare parses. The second line, after the
# non-breaking spaces, is what extract_err_type and extract_attr_access_var read.
def msg_argument(actual, expected, param, func):
    return (f'Argument of type "{actual}" cannot be assigned to parameter "{param}" '
            f'of type "{expected}" in function "{func}"\n{NBSP}"{actual}" is not assignable to "{expected}"')


def msg_return(actual, expected):
    return (f'Type "{actual}" is not assignable to return type "{expected}"\n'
            f'{NBSP}"{actual}" is not assignable to "{expected}"')


def msg_attribute(attr, cls):
    return f'Cannot access attribute "{attr}" for class "{cls}"\n{NBSP}Attribute "{attr}" is unknown'


def msg_module_attribute(attr, module):
    return f'"{attr}" is not a known attribute of module "{module}"'


def msg_optional(attr):
    return f'"{attr}" is not a known attribute of "None"'


def msg_undefined(name):
    return f'"{name}" is not defined'


# ---------- mypy ----------
MYPY_CALL = {'call-arg', 'call-overload'}
# Other mypy codes with a Pyright counterpart. TypeCare only treats the six rules
# above specially, but reportCallIssue must not swallow operator errors.
MYPY_OTHER = {'operator': 'reportOperatorIssue', 'index': 'reportIndexIssue',
              'assignment': 'reportAssignmentType', 'import-not-found': 'reportMissingImports'}


def convert_mypy(rec):
    code, m = rec.get('code'), rec['message']
    rule, message = f'mypy:{code}', m
    if code == 'arg-type':
        g = re.search(r'Argument (\S+) to "(.*?)" has incompatible type "(.*)"; expected "(.*)"$', m)
        if g:
            rule, message = 'reportArgumentType', msg_argument(g[3], g[4], f'arg{g[1]}', g[2])
        else:
            rule = 'reportArgumentType'
    elif code == 'return-value':
        g = re.search(r'\(got "(.*)", expected "(.*)"\)', m)
        rule = 'reportReturnType'
        if g:
            message = msg_return(g[1], g[2])
    elif code in ('attr-defined', 'union-attr'):
        g = re.search(r'^Item "(.*?)" of ".*" has no attribute "(.*?)"', m) or \
            re.search(r'^"(.*?)" has no attribute "(.*?)"', m)
        if g and g[1] == 'None':
            rule, message = 'reportOptionalMemberAccess', msg_optional(g[2])
        elif g:
            rule, message = 'reportAttributeAccessIssue', msg_attribute(g[2], g[1])
        else:
            rule = 'reportAttributeAccessIssue'
    elif code == 'name-defined':
        g = re.search(r'Name "(.*?)" is not defined', m)
        rule = 'reportUndefinedVariable'
        if g:
            message = msg_undefined(g[1])
    elif code in MYPY_CALL:
        rule = 'reportCallIssue'
    elif code == 'override':
        rule = 'reportIncompatibleMethodOverride'
    elif code in MYPY_OTHER:
        rule = MYPY_OTHER[code]
    line = rec['line'] - 1
    return diag(rec['file'], line, rec.get('column', 0), (rec.get('end_line') or rec['line']) - 1,
                rec.get('end_column') or rec.get('column', 0), 'error' if rec['severity'] == 'error' else 'warning',
                rule, message)


def mypy_cache_dir():
    # One cache per concurrent worker, so parallel runs never share a cache.
    root = os.environ.get('TYPECARE_MYPY_CACHE', '/tmp/typecare_mypy_cache')
    os.makedirs(root, exist_ok=True)
    for i in range(64):
        lock = open(os.path.join(root, f'{i}.lock'), 'w')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return os.path.join(root, str(i)), lock
        except OSError:
            lock.close()
    raise RuntimeError('No free mypy cache slot')


def run_mypy(target):
    cache, lock = mypy_cache_dir()
    cmd = [sys.executable, '-m', 'mypy', '--output', 'json', '--no-error-summary',
           '--config-file', os.environ['TYPECARE_MYPY_CONFIG'], '--cache-dir', cache, target]
    p = subprocess.run(cmd, capture_output=True, text=True)
    lock.close()
    out = []
    for line in p.stdout.splitlines():
        line = line.strip()
        if not line.startswith('{'):
            continue
        rec = json.loads(line)
        if rec.get('severity') == 'note':
            continue
        out.append(rec)
    if p.returncode not in (0, 1) or (p.returncode == 1 and not out):
        raise RuntimeError(f'mypy exit {p.returncode}: {p.stderr[-500:] or p.stdout[-500:]}')
    return [convert_mypy(r) for r in out]


# ---------- Pyrefly ----------
PYREFLY_CALL = {'bad-argument-count', 'missing-argument', 'unexpected-keyword', 'not-callable',
                'no-matching-overload', 'bad-keyword-argument', 'unexpected-positional-argument'}
PYREFLY_OTHER = {'unsupported-operation': 'reportOperatorIssue', 'bad-index': 'reportIndexIssue',
                 'bad-assignment': 'reportAssignmentType', 'missing-import': 'reportMissingImports'}


def convert_pyrefly(rec):
    name, m = rec.get('name'), rec.get('description') or rec.get('concise_description', '')
    first = m.split('\n')[0]
    rule, message = f'pyrefly:{name}', m
    if name == 'bad-argument-type':
        g = re.search(r'Argument `(.*?)` is not assignable to parameter `(.*?)` with type `(.*?)` in function `(.*?)`', first)
        rule = 'reportArgumentType'
        if g:
            message = msg_argument(g[1], g[3], g[2], g[4])
    elif name == 'bad-return':
        g = re.search(r'Returned type `(.*?)` is not assignable to declared return type `(.*?)`', first)
        rule = 'reportReturnType'
        if g:
            message = msg_return(g[1], g[2])
    elif name == 'missing-attribute':
        g = re.search(r'Object of class `(.*?)` has no attribute `(.*?)`', first)
        mod = re.search(r'No attribute `(.*?)` in module `(.*?)`', first)
        cls = re.search(r'Class `(.*?)` has no class attribute `(.*?)`', first)
        if g and g[1] in ('NoneType', 'None'):
            rule, message = 'reportOptionalMemberAccess', msg_optional(g[2])
        elif g:
            rule, message = 'reportAttributeAccessIssue', msg_attribute(g[2], g[1])
        elif mod:
            rule, message = 'reportAttributeAccessIssue', msg_module_attribute(mod[1], mod[2])
        elif cls:
            rule, message = 'reportAttributeAccessIssue', msg_attribute(cls[2], f'type[{cls[1]}]')
        else:
            rule = 'reportAttributeAccessIssue'
    elif name == 'unknown-name':
        g = re.search(r'Could not find name `(.*?)`', first)
        rule = 'reportUndefinedVariable'
        if g:
            message = msg_undefined(g[1])
    elif name in PYREFLY_CALL:
        rule = 'reportCallIssue'
    elif name == 'bad-override':
        rule = 'reportIncompatibleMethodOverride'
    elif name in PYREFLY_OTHER:
        rule = PYREFLY_OTHER[name]
    sev = {'error': 'error', 'warn': 'warning', 'warning': 'warning'}.get(rec.get('severity'), 'information')
    return diag(rec['path'], rec['line'] - 1, rec['column'] - 1, rec.get('stop_line', rec['line']) - 1,
                rec.get('stop_column', rec['column']) - 1, sev, rule, message)


def run_pyrefly(target):
    cmd = [os.environ.get('TYPECARE_PYREFLY', 'pyrefly'), 'check', target, '--preset',
           os.environ.get('TYPECARE_PYREFLY_PRESET', 'default'), '--output-format', 'json']
    p = subprocess.run(cmd, capture_output=True, text=True)
    try:
        data = json.loads(p.stdout)
    except ValueError:
        raise RuntimeError(f'pyrefly exit {p.returncode}: {p.stderr[-500:]}')
    errors = data['errors'] if isinstance(data, dict) else data
    return [convert_pyrefly(r) for r in errors]


def main():
    args = sys.argv[1:]
    if CHECKER == 'pyright':
        os.execvp(REAL_PYRIGHT, [REAL_PYRIGHT, *args])
    if args[:1] == ['--version']:
        print(f'typecare-checker {CHECKER}')
        return
    target = args[-1]
    abs_target = os.path.abspath(target)
    try:
        diags = run_mypy(target) if CHECKER == 'mypy' else run_pyrefly(target)
    except Exception as exc:  # leave the JSON empty so TypeCare skips this candidate
        log(f'FAILED {target}: {exc}')
        sys.exit(2)
    keep = []
    for d in diags:
        if os.path.abspath(d['file']) == abs_target:
            d['file'] = abs_target
            keep.append(d)
    n = sum(d['severity'] == 'error' for d in keep)
    print(json.dumps({'version': f'typecare-checker-{CHECKER}', 'time': str(int(time.time() * 1000)),
                      'generalDiagnostics': keep,
                      'summary': {'filesAnalyzed': 1, 'errorCount': n,
                                  'warningCount': len(keep) - n, 'informationCount': 0}}, indent=2))


if __name__ == '__main__':
    main()

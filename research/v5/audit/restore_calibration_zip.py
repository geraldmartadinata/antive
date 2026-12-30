"""Validate/restore only published calibration report ZIPs; no arbitrary archive paths."""
import argparse,json,hashlib,re,stat,zipfile
from pathlib import Path

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def restore(path,root):
    m=json.loads(path.with_suffix('.manifest.json').read_bytes());s=m['system'];f=m['fold']
    assert m['schema']==1 and m['kind']=='calibration_fold' and re.fullmatch(r'B2|L[123]',s) and type(f) is int and 1<=f<=5
    assert m['archive']==path.name==f'{s}-outer_{f}.zip' and sha(path)==m['archive_sha256'] and path.stat().st_size==m['archive_bytes']
    expected={f'{s}/outer_{f}{suffix}' for suffix in ('.json','.export.json','.reliability.csv','.risk_coverage.csv')}
    assert set(m['members'])==expected
    with zipfile.ZipFile(path) as z:
        infos=z.infolist();assert {i.filename for i in infos}==expected and len(infos)==len(expected)
        for i in infos:
            mode=i.external_attr>>16;assert not i.is_dir() and (stat.S_IFMT(mode) in (0,stat.S_IFREG)) and i.file_size==m['members'][i.filename]['bytes'] and 0<=i.file_size<=50_000_000
            with z.open(i) as handle:content=handle.read(50_000_001)
            assert len(content)==i.file_size and hashlib.sha256(content).hexdigest()==m['members'][i.filename]['sha256']
            destination=root/i.filename
            assert not destination.is_symlink() and not destination.parent.is_symlink() and not root.is_symlink()
            destination.parent.mkdir(parents=True,exist_ok=True)
            if destination.exists():assert destination.read_bytes()==content
            else:destination.write_bytes(content)
    return dict(archive=path.name,archive_sha256=m['archive_sha256'],members=len(expected),status='PASS')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--destination',type=Path,required=True);p.add_argument('--archive',type=Path,action='append',required=True);a=p.parse_args()
    print(json.dumps([restore(path,a.destination) for path in a.archive],indent=2))
if __name__=='__main__':main()

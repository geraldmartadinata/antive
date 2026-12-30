"""Fictional-only schema/resumption/scoring tests; never CORD data."""
import json,subprocess,tempfile,unittest
from pathlib import Path
from .checkpoint import BASE,R3,ORDER,keys,validate,relpath,published_prefix
from .run_group import next_group,complete_local,prepare_attempt
from .score_complete import score_rows
def fixture(role,group,status="correct"):
    rows=[{"sample_ordinal":i,"condition":c,"image_sha256":"a"*64,"status":status,"exclusion_reason":None,"error_kind":None,"code_version":BASE if role=="baseline" else R3} for i,c in keys(role,group)]
    return rows
def encode(rows):return ("\n".join(json.dumps(r,separators=(",",":")) for r in rows)+"\n").encode()
class Tests(unittest.TestCase):
    def test_schema(self):
        rows=fixture("baseline",1);self.assertEqual(len(validate(encode(rows),"baseline",1)),125)
        for mutate in (lambda x:x.append(x[-1]),lambda x:x.reverse(),lambda x:x[0].update(gold=12),lambda x:x[0].update(code_version=R3),lambda x:x[0].update(image_sha256="bad"),lambda x:x[0].update(exclusion_reason="missing",status="excluded")):
            rows=fixture("baseline",1);mutate(rows)
            with self.assertRaises(ValueError):validate(encode(rows),"baseline",1)
    def test_order(self):
        next_group([],"baseline",1)
        with self.assertRaises(ValueError):next_group([],"baseline",2)
        with self.assertRaises(ValueError):next_group([{}],"baseline",1)
        with self.assertRaises(ValueError):next_group([{}]*12,"baseline",12)
        next_group([{}]*12,"candidate",1)
    def test_local_recover(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);prepare_attempt(p,"baseline",1,"a"*40)
            (p/"partial.jsonl").write_bytes(encode(fixture("baseline",1)[:5]))
            self.assertIsNone(complete_local(p,"baseline",1))
            with self.assertRaises(ValueError):prepare_attempt(p,"baseline",1,"a"*40)
            note=p/"note.json";note.write_text(json.dumps({"decision":"RESUME_INCOMPLETE_GROUP","role":"baseline","group":1,"remote_commit":"a"*40,"outage":"fictional interruption"}))
            prepare_attempt(p,"baseline",1,"a"*40,note)
            self.assertFalse((p/"partial.jsonl").exists());self.assertEqual(len(list((p/"abandoned").iterdir())),1)
            rows=fixture("baseline",1)
            (p/"partial.jsonl").write_bytes(encode(rows))
            with self.assertRaises(ValueError):complete_local(p,"baseline",1)
            starts=[{k:r[k] for k in ("sample_ordinal","condition","image_sha256")} for r in rows]
            (p/"started.jsonl").write_bytes(encode(starts+[starts[-1]]))
            with self.assertRaises(ValueError):complete_local(p,"baseline",1)
            (p/"started.jsonl").write_bytes(encode(starts))
            final=complete_local(p,"baseline",1);self.assertEqual(final.read_bytes(),encode(fixture("baseline",1)))
            self.assertEqual(complete_local(p,"baseline",1),final)
            (p/"FATAL.json").write_text("{}")
            with self.assertRaises(ValueError):complete_local(p,"baseline",1)
    def test_fatal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"FATAL.json").write_text("{}")
            with self.assertRaises(ValueError):complete_local(p,"baseline",1)
    def test_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            def git(*args):return subprocess.check_output(["git","-C",d,*args],stderr=subprocess.DEVNULL).decode().strip()
            git("init","-q");git("config","user.name","Fixture");git("config","user.email","fixture@example.invalid")
            def publish(role,group,rows):
                f=p/relpath(role,group);f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(encode(rows));git("add",".");git("commit","-qm","fixture");h=git("rev-parse","HEAD");git("update-ref","refs/remotes/origin/ml-v5",h);return h
            h=publish("baseline",1,fixture("baseline",1));self.assertEqual(len(published_prefix(p,h)),1)
            h=publish("baseline",3,fixture("baseline",3))
            with self.assertRaises(ValueError):published_prefix(p,h)
            # restore contiguous prefix for cross-role mismatch test
            publish("baseline",2,fixture("baseline",2))
            for g in range(4,13):publish("baseline",g,fixture("baseline",g))
            r=fixture("candidate",1);r[0]["image_sha256"]="b"*64;h=publish("candidate",1,r)
            with self.assertRaises(ValueError):published_prefix(p,h)
    def test_scorer_requires_complete_and_paired(self):
        b={};c={}
        for role,group in ORDER:
            rows=b if role=="baseline" else c
            for r in fixture(role,group,"empty" if role=="baseline" else "correct"):rows[(r["sample_ordinal"],r["condition"])]=r
        self.assertTrue(score_rows(b,c)["numeric_pass"])
        key=next(iter(c));old=c.pop(key)
        with self.assertRaises(ValueError):score_rows(b,c)
        c[key]=old;old["image_sha256"]="c"*64
        with self.assertRaises(ValueError):score_rows(b,c)
if __name__=="__main__":unittest.main()

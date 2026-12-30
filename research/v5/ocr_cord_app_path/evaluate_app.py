"""Secondary browser-preprocessed CORD OCR. No raw logs, no test before freeze."""
from __future__ import annotations
import argparse
import contextlib
import fcntl
import importlib.metadata
import importlib.util
import io
import json
import logging
import os
from pathlib import Path
import platform
import random
import re
import sys
import time

# The primary evaluator is imported from the exact frozen source checkout,
# verified before any image work.
from research.v5.ocr_cord.common import CONDITIONS, gold_total, transform
from research.v5.ocr_cord import evaluate as primary
from research.v5.ocr_cord.dataset import BASELINE, MANIFEST, checked_file, digest, file_sha, freeze_check, git

PRIMARY_COMMIT="9f11a6b73c076a5101cb62a4d546292526d36e82"
PRIMARY_SHA="6fc56d563382f5b1cd43c526c18b64d2b32428daba933ef439d11ade8389df5d"
AMENDMENT_COMMIT="fa7e99653a1344dbec1d771c38570fe87d19f59a"
AMENDMENT_SHA="1446e9da43fbf1689f183cbe303bf22c60a7bd45a7ce7c1fd67dc3651d6df51c"
AMENDMENT_REL="research/v5/ocr_cord_app_path/AMENDMENT_2.md"
JS_REL="design/antive-v2/receipt-ocr.js"
JS_SHA="a212a8664926c826f49192ef7aad9221fcceafdaac158f0eb23ea0950c949280"
PLAYWRIGHT_VERSION="1.62.0"
CHROMIUM_VERSION="151.0.7922.34"
CHROMIUM_SHA="e11fc9ce65c96313476f7ee9844b6fb6a9220fb048693cfe9eee00acf4170a9f"
ORIGIN="http://127.0.0.1:19431"
DOC=ORIGIN+"/"
SCRIPT=ORIGIN+"/receipt-ocr.js"
API=ORIGIN+"/api/ocr/parse"
MAX_UPLOAD=4*1024*1024
MAX_INPUT=12*1024*1024
ORDINALS=(13,21,24,28,31,42,45,58,69,70,71,72,76,83,87,88,90,93,94,99)
assert tuple(sorted(random.Random(20261230).sample(range(100),20)))==ORDINALS
HTML="""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:,"><title>Local OCR test</title>
<style>dialog:not([open]){display:none}dialog canvas{max-width:350px;max-height:260px} [hidden]{display:none!important}</style>
</head><body><div id="ocr" data-antive-ocr></div><script src="/receipt-ocr.js"></script></body></html>"""
FATAL=set(primary.FATAL_ERRORS)|{"browser_request_contract","browser_unexpected_request","browser_unexpected_scan_error","browser_automation_error"}
# Use fixed English app messages, never retain arbitrary dialog contents.
PREVIEW_FAIL="The image couldn’t be opened."
BIG="The image is too large. Try cropping to the checkout summary."
FILE="Choose a valid PNG, JPG, or WebP up to 12 MB."

def verify_isolated():
    if os.environ.get("ORT_DISABLE_TELEMETRY")!="1":
        raise ValueError("ORT telemetry disabled before launch is required")
    rows=Path("/proc/net/route").read_text().splitlines()
    if rows and (len(rows)!=1 or not rows[0].lstrip().startswith("Iface")):
        raise ValueError("IPv4 network route present")
    devs=[r.split(":",1)[0].strip() for r in Path("/proc/net/dev").read_text().splitlines()[2:]]
    if devs!=["lo"]:raise ValueError("Only namespace loopback allowed")
    if any(l.split()[-1]!="lo" for l in Path("/proc/net/ipv6_route").read_text().splitlines() if l.strip()):
        raise ValueError("Unexpected IPv6 route")
    for fd in Path("/proc/self/fd").iterdir():
        try:link=os.readlink(fd)
        except FileNotFoundError:continue
        if link.startswith("socket:"):raise ValueError("Inherited socket")
    return {"ort_telemetry_disabled":True,"only_loopback":True,"ipv4_routes":0,"ipv6_nonloopback_routes":0,
            "inherited_socket_fds":0}

def check_amendment(a):
    for module_name in ("research.v5.ocr_cord.common","research.v5.ocr_cord.dataset","research.v5.ocr_cord.evaluate"):
        module=sys.modules[module_name]
        if not Path(module.__file__).resolve().is_relative_to(a.source_root):
            raise ValueError("Primary evaluator imported from wrong checkout")
    freeze_check(PRIMARY_COMMIT,PRIMARY_SHA)
    # Local primary git object DB includes the separately committed amendment.
    if digest(git(a.source_root,"show",f"{AMENDMENT_COMMIT}:{AMENDMENT_REL}"))!=AMENDMENT_SHA:
        raise ValueError("Secondary amendment commit/hash mismatch")
    if git(a.source_root,"status","--porcelain","--","research/v5/ocr_cord"):
        raise ValueError("Frozen primary evaluator changed")
    if file_sha(a.amendment)!=AMENDMENT_SHA:
        raise ValueError("Working amendment differs from committed bytes")
    if not re.fullmatch(r"[a-f0-9]{40}",a.harness_commit):
        raise ValueError("Exact committed harness identity required")
    folder="research/v5/ocr_cord_app_path"
    if git(a.source_root,"rev-parse","HEAD").decode().strip()!=a.harness_commit:
        raise ValueError("Source checkout is not committed harness")
    if Path(__file__).resolve().parent!=(a.source_root/folder).resolve():
        raise ValueError("Harness imported from wrong checkout")
    if git(a.source_root,"status","--porcelain","--",folder):
        raise ValueError("Dirty app-path source")
    pins={}
    for name in ("AMENDMENT_2.md","evaluate_app.py","summarize_app.py","browser_install_receipt.json"):
        rel=f"{folder}/{name}"
        actual=file_sha(a.source_root/rel)
        if digest(git(a.source_root,"show",f"{a.harness_commit}:{rel}"))!=actual:
            raise ValueError("Committed app-path source hash mismatch")
        pins[name]=actual
    return pins

def check_browser(a):
    if not a.chromium.is_file() or a.chromium.is_symlink() or file_sha(a.chromium)!=CHROMIUM_SHA:
        raise ValueError("Pinned browser executable missing/hash mismatch")
    if importlib.util.find_spec("playwright") is None:
        # Explicitly appended, never shadow the verified primary venv packages.
        if a.playwright_package_root is None:raise ValueError("Playwright unavailable")
        sys.path.append(str(a.playwright_package_root.resolve()))
    if importlib.metadata.version("playwright")!=PLAYWRIGHT_VERSION:
        raise ValueError("Playwright pin mismatch")
    return {"playwright":PLAYWRIGHT_VERSION,"chromium_version_expected":CHROMIUM_VERSION,
            "chromium_executable_sha256":CHROMIUM_SHA}

def check_app(a):
    if a.mode in ("smoke","validation") and (a.role!="baseline" or a.runtime_commit!=BASELINE):
        raise ValueError("Synthetic/validation baseline only on exact main")
    if a.mode=="test":
        if not a.test_authorized or a.frozen_candidate_root is None or not a.frozen_candidate_commit:
            raise ValueError("Test requires coordinator authorization and exact frozen parser candidate")
        ci=primary.runtime_identity(a.frozen_candidate_root.resolve(),"candidate",a.frozen_candidate_commit)
        if file_sha(a.frozen_candidate_root/JS_REL)!=JS_SHA:
            raise ValueError("Candidate browser JS changed")
        if a.role=="baseline" and a.runtime_commit!=BASELINE:
            raise ValueError("Test baseline not exact main")
        if a.role=="candidate" and a.runtime_commit!=ci["commit"]:
            raise ValueError("Test candidate different from frozen candidate commit")
    identity=primary.runtime_identity(a.runtime_root.resolve(),a.role,a.runtime_commit)
    js=a.runtime_root/JS_REL
    if file_sha(js)!=JS_SHA or git(a.runtime_root,"status","--porcelain","--",JS_REL):
        raise ValueError("Browser JS differs from exact main")
    return identity,js.read_bytes()

def parse_api_response(response):
    # Verbatim status/mime-of-result semantics of primary.call after transport;
    # the actual POST is issued once in route handler, not repeated for scoring.
    code=response.status_code
    if code!=200:
        kind={413:"upload_limit",415:"unsupported_type",422:"unreadable_image",503:"runtime_unavailable"}.get(code,"unexpected_http")
        return None,kind,code
    if response.headers.get("Cache-Control")!="no-store":
        return None,"invalid_api_contract",code
    try:
        payload=response.json()
        pred=payload["draft"]["price"]
        if pred is not None and (type(pred) is not int or not 0<=pred<=10**12):
            return None,"invalid_api_contract",code
    except Exception:
        return None,"invalid_api_contract",code
    return pred,None,code

class BrowserScans:
    """Route the unmodified app's actual POST to local in-process TestClient."""
    def __init__(self,browser,client,js):
        self.browser=browser;self.client=client;self.js=js

    def scan(self,raw:bytes,mime:str)->dict:
        state={"pred":None,"error_kind":None,"http_status":None,"upload_sha256":None,"upload_bytes":None,
               "app_reject_phase":None,"unexpected_requests":0,"post_count":0,"preview_approved":False}
        ctx=None
        try:
            ctx=self.browser.new_context(service_workers="block",accept_downloads=False,
                  java_script_enabled=True, viewport={"width":1000,"height":800})
            # Routing disables HTTP cache in Playwright. Every network request
            # is fulfilled locally or aborted inside an isolated native namespace.
            def route_request(route):
                req=route.request
                u=req.url
                try:
                    if u==DOC and req.method=="GET":
                        route.fulfill(status=200,content_type="text/html; charset=utf-8",body=HTML,
                                      headers={"Cache-Control":"no-store"})
                        return
                    if u==SCRIPT and req.method=="GET":
                        route.fulfill(status=200,content_type="text/javascript; charset=utf-8",body=self.js,
                                      headers={"Cache-Control":"no-store"})
                        return
                    if u==API:
                        state["post_count"]+=1
                        headers=req.all_headers()
                        body=req.post_data_buffer
                        if (state["post_count"]!=1 or not state["preview_approved"] or req.method!="POST"
                            or not isinstance(body,bytes) or not body or len(body)>MAX_UPLOAD
                            or headers.get("content-type")!="image/jpeg" or headers.get("x-antive-ocr-consent")!="1"
                            or headers.get("origin")!=ORIGIN or req.frame.url!=DOC or not body.startswith(b"\xff\xd8\xff")):
                            state["error_kind"]="browser_request_contract";route.abort();return
                        state["upload_bytes"]=len(body)
                        state["upload_sha256"]=digest(body)
                        with open(os.devnull,"w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                            response=self.client.post("/api/ocr/parse",content=body,
                                headers={"Content-Type":headers["content-type"],"X-Antive-OCR-Consent":headers["x-antive-ocr-consent"]})
                        pred,err,code=parse_api_response(response)
                        state.update(pred=pred,error_kind=err,http_status=code)
                        # UI sees same response in process memory only. No text
                        # is logged, retained, printed or written in evidence.
                        reply_headers={k:v for k,v in response.headers.items() if k.lower() not in ("content-length","transfer-encoding","connection")}
                        route.fulfill(status=code,headers=reply_headers,body=response.content)
                        return
                    state["unexpected_requests"]+=1
                    state["error_kind"]="browser_unexpected_request";route.abort()
                except Exception:
                    if state["error_kind"] is None:state["error_kind"]="runtime_exception"
                    try:route.abort()
                    except Exception:pass
            ctx.route("**/*",route_request)
            page=ctx.new_page()
            # No console, screenshot, tracing, HAR, video, response logs.
            page.goto(DOC,wait_until="domcontentloaded",timeout=10000)
            page.wait_for_selector("#ocr .ocr-trigger",state="attached",timeout=10000)
            # Diagnostic listener only. App functions/source remain unmodified.
            page.evaluate("""()=>{window.__ocrStarts=0; document.querySelector('#ocr')
              .addEventListener('antive:receipt-start',()=>window.__ocrStarts++)}""")
            page.locator("#ocr .ocr-trigger").click(timeout=10000)
            ext={"image/png":"png","image/jpeg":"jpg","image/webp":"webp"}.get(mime,"bin")
            page.locator("#ocr input.ocr-file").set_input_files({"name":"input."+ext,"mimeType":mime,"buffer":raw},timeout=30000)
            # The input triggers the real preview decode; wait for either its
            # consent button or the original deterministic failure message.
            page.wait_for_function("""()=>{const p=document.querySelector('.ocr-sample-dialog');
                if(!p||!p.open)return false;
                const ok=p.querySelector('button.ocr-action');
                const st=p.querySelector('.ocr-status');
                return (ok&&!ok.hidden) || (st && st.textContent==="The image couldn’t be opened.");
              }""",timeout=45000)
            if page.locator(".ocr-sample-dialog button.ocr-action").evaluate("(el)=>el.hidden"):
                msg=page.locator(".ocr-sample-dialog .ocr-status").text_content()
                if msg!=PREVIEW_FAIL or state["post_count"] or state["error_kind"]:
                    state["error_kind"]=state["error_kind"] or "browser_unexpected_scan_error"
                else:
                    state["error_kind"]="app_rejected";state["app_reject_phase"]="preview"
                return state

            # Explicit consent click required before any local API request.
            if state["post_count"] or state["error_kind"]:
                state["error_kind"]=state["error_kind"] or "browser_request_contract";return state
            state["preview_approved"]=True
            page.locator(".ocr-sample-dialog button.ocr-action").click(timeout=10000)
            page.wait_for_function("""()=>{const panel=document.querySelector('#ocr .ocr-dialog:not(.ocr-sample-dialog)');
                 return window.__ocrStarts===1 && panel && panel.querySelector('.ocr-loading').hidden}""",timeout=90000)
            if state["post_count"]==0 and state["error_kind"] is None:
                msg=page.locator("#ocr .ocr-dialog:not(.ocr-sample-dialog) .ocr-status").text_content()
                if msg in (BIG,FILE):
                    state["error_kind"]="app_rejected";state["app_reject_phase"]="scan"
                else:state["error_kind"]="browser_unexpected_scan_error"
            if state["unexpected_requests"]:state["error_kind"]="browser_unexpected_request"
            if state["post_count"]>1:state["error_kind"]="browser_request_contract"
            return state
        except Exception:
            # Never stringify browser exceptions: DOM/URL may contain data.
            state["error_kind"]=state["error_kind"] or "browser_automation_error"
            return state
        finally:
            if ctx is not None:
                try:ctx.close()
                except Exception:pass

def smoke(scanner):
    from PIL import Image,ImageDraw,ImageFont
    img=Image.new("RGB",(1000,320),"white");d=ImageDraw.Draw(img)
    face=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",44)
    d.text((50,40),"ANTIVE TEST",fill="black",font=face)
    d.text((50,130),"TOTAL PEMBAYARAN Rp 12.345",fill="black",font=face)
    d.text((50,235),"TERIMA KASIH",fill="black",font=face)
    buf=io.BytesIO(); img.save(buf,format="PNG")
    raw=buf.getvalue();positive=scanner.scan(raw,"image/png")
    if (positive["pred"]!=12345 or positive["error_kind"] or positive["http_status"]!=200
        or positive["post_count"]!=1 or not positive["upload_sha256"]):
        # No raw value except known synthetic expected; error kind safe.
        raise RuntimeError("Synthetic browser OCR failed: "+str(positive["error_kind"]))
    # Size rejection is checked before decoding. PNG signature + padding only,
    # guaranteed 12MiB+1B. No receipt data in negative fixture.
    big=raw+b"\x00"*(MAX_INPUT+1-len(raw))
    negative=scanner.scan(big,"image/png")
    if (negative["error_kind"]!="app_rejected" or negative["app_reject_phase"]!="preview"
        or negative["post_count"]!=0 or negative["pred"] is not None):
        raise RuntimeError("Synthetic browser size cap failed")
    return {"status":"pass","synthetic_expected":12345,"http_status":200,
            "upload_count":1,"upload_bytes":positive["upload_bytes"],"upload_sha256":positive["upload_sha256"],
            "oversize_pre_request_rejected":True,"oversize_post_count":0}

def write_provenance(path,metadata):
    with path.open("x",encoding="utf8") as f:
        json.dump(metadata,f,indent=2,allow_nan=False);f.write("\n");f.flush();os.fsync(f.fileno())

def evaluate(a,scanner,metadata):
    import pyarrow.parquet as pq
    split=a.mode
    checked_file(a.data,split)
    ordinals=ORDINALS if split=="validation" else range(100)
    target=a.private_root.resolve()/(a.mode+"-"+a.role)
    if target.is_relative_to(a.source_root.resolve()) or target.is_relative_to(a.runtime_root.resolve()):
        raise ValueError("Journal must be outside all source roots")
    # One attempt directory only. Any interruption remains stopped, not resumed.
    target.mkdir(parents=True,mode=0o700,exist_ok=False)
    with (target/"evaluation.lock").open("x") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        metadata.update({"dataset":MANIFEST["dataset"],"dataset_revision":MANIFEST["revision"],
              "dataset_sha256":MANIFEST["splits"][split]["sha256"],"split":split,"role":a.role,
              "n_requested":len(ordinals),"conditions":list(CONDITIONS),
              "frozen_candidate_commit":a.frozen_candidate_commit if split=="test" else None})
        write_provenance(target/"provenance.json",metadata)
        parquet=pq.ParquetFile(a.data)
        if parquet.metadata.num_rows!=100:raise ValueError("Wrong official split count")
        completed=0
        for ordinal,batch in enumerate(parquet.iter_batches(batch_size=1,columns=["image","ground_truth"])):
            if ordinal not in ordinals:continue
            record=batch.to_pylist()[0]
            ident=f"cord-v2-{split}-{ordinal:03d}"
            raw=record["image"]["bytes"]
            if not isinstance(raw,bytes):raise ValueError("Unexpected image structure")
            source_sha=digest(raw);gold,exclude=gold_total(record["ground_truth"])
            for condition in CONDITIONS:
                image_sha=None;image=None;mime=None
                try:image,mime=transform(raw,condition,ordinal);image_sha=digest(image)
                except Exception:pass
                start={"id":ident,"condition":condition,"image_sha256":image_sha}
                primary.append(target/"started.jsonl",start)
                if image is None:
                    answer={"pred":None,"error_kind":"transform_error","http_status":None,"upload_sha256":None,
                      "upload_bytes":None,"app_reject_phase":None,"unexpected_requests":0,"post_count":0,"preview_approved":False}
                else:answer=scanner.scan(image,mime)
                status="excluded" if exclude else "empty" if answer["pred"] is None else "correct" if answer["pred"]==gold else "wrong"
                row={**start,"source_sha256":source_sha,"gold":gold,"exclusion_reason":exclude,"status":status,**answer}
                primary.append(target/"rows.jsonl",row);completed+=1
                if answer["error_kind"] in FATAL:
                    print(json.dumps({"status":"stopped_fatal","observed_rows":completed,"error_kind":answer["error_kind"]}),flush=True)
                    raise SystemExit(2)
            if completed%25==0:print(json.dumps({"status":"running","observed_rows":completed}),flush=True)
        if completed!=len(ordinals)*5:raise ValueError("Incomplete observed units")
        print(json.dumps({"status":"complete","observed_rows":completed}),flush=True)

def check_validation_gate(a,provenance):
    folder=a.private_root.resolve()/"validation-baseline"
    val=json.loads((folder/"provenance.json").read_text())
    for key in ("environment","browser","privacy","frontend_js_sha256","harness_sha256","harness_commit",
                "summary_sha256","browser_install_receipt_sha256","amendment_sha256","primary_protocol_sha256"):
        if val[key]!=provenance[key]:raise ValueError("Validation gate provenance mismatch")
    if (val.get("split")!="validation" or val.get("role")!="baseline" or val.get("n_requested")!=len(ORDINALS)
        or val["runtime"]["commit"]!=BASELINE or val["dataset_sha256"]!=MANIFEST["splits"]["validation"]["sha256"]):
        raise ValueError("Validation gate identity mismatch")
    expected={(f"cord-v2-validation-{i:03d}",cond) for i in ORDINALS for cond in CONDITIONS}
    observed=[]
    for filename in ("started.jsonl","rows.jsonl"):
        keys={}
        for line in (folder/filename).read_text().splitlines():
            r=json.loads(line); k=(r["id"],r["condition"])
            if k in keys or r.get("error_kind") in FATAL:
                raise ValueError("Invalid validation journal")
            keys[k]=r["image_sha256"]
        if set(keys)!=expected:raise ValueError("Validation not completed; test forbidden")
        observed.append(keys)
    if observed[0]!=observed[1]:raise ValueError("Validation start/completion identity mismatch")

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=("smoke","validation","test"),required=True)
    p.add_argument("--role",choices=("baseline","candidate"),default="baseline")
    p.add_argument("--source-root",type=Path,required=True)
    p.add_argument("--amendment",type=Path,required=True)
    p.add_argument("--harness-commit",required=True)
    p.add_argument("--runtime-root",type=Path,required=True)
    p.add_argument("--runtime-commit",required=True)
    p.add_argument("--chromium",type=Path,required=True)
    p.add_argument("--playwright-package-root",type=Path)
    p.add_argument("--data",type=Path)
    p.add_argument("--private-root",type=Path,required=True)
    p.add_argument("--frozen-candidate-root",type=Path)
    p.add_argument("--frozen-candidate-commit")
    p.add_argument("--test-authorized",action="store_true")
    a=p.parse_args()
    a.source_root=a.source_root.resolve(); a.runtime_root=a.runtime_root.resolve()
    private=a.private_root.resolve()
    if private.is_relative_to(a.source_root) or private.is_relative_to(a.runtime_root):
        raise ValueError("Private output root must be outside source/runtime checkout")
    if a.mode!="test" and (a.test_authorized or a.frozen_candidate_root or a.frozen_candidate_commit):
        p.error("Candidate/test flags only for explicit test gate")
    if a.mode=="smoke" and a.data:p.error("Synthetic smoke may not access dataset")
    if a.mode!="smoke" and a.data is None:p.error("Dataset path required")
    iso=verify_isolated();source_pins=check_amendment(a)
    env=primary.environment()
    browser_info=check_browser(a)
    runtime,js=check_app(a)
    # Verify source paths and exact primary core independent of caller CWD.
    logging.disable(logging.CRITICAL)
    # Create driver pipe before primary.make_client patches Python network calls.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(a.chromium.resolve()),headless=True,
             args=["--no-sandbox","--disable-background-networking","--disable-component-update",
                   "--disable-sync","--disable-default-apps","--no-first-run","--no-default-browser-check"])
        try:
            if browser.version!=CHROMIUM_VERSION:raise ValueError("Observed Chromium version drift")
            browser_info["chromium_observed"]=browser.version
            client=primary.make_client(a.runtime_root)
            scanner=BrowserScans(browser,client,js)
            provenance={"secondary":"posthoc_browser_preprocess_api_only","primary_protocol_commit":PRIMARY_COMMIT,
                 "primary_protocol_sha256":PRIMARY_SHA,"amendment_commit":AMENDMENT_COMMIT,"amendment_sha256":AMENDMENT_SHA,
                 "runtime":runtime,"environment":env,"browser":browser_info,"privacy":iso,"frontend_js_sha256":JS_SHA,
                 "harness_commit":a.harness_commit,"harness_sha256":source_pins["evaluate_app.py"],
                 "summary_sha256":source_pins["summarize_app.py"],"browser_install_receipt_sha256":source_pins["browser_install_receipt.json"]}
            if a.mode=="smoke":
                path=a.private_root.resolve()/"smoke"
                path.mkdir(parents=True,exist_ok=False,mode=0o700)
                write_provenance(path/"provenance.json",provenance)
                evidence=smoke(scanner)
                write_provenance(path/"smoke.json",evidence)
                print(json.dumps(evidence))
            else:
                # Smoke is a separately completed prior run, not repeated.
                evidence=json.loads((a.private_root.resolve()/"smoke"/"smoke.json").read_text())
                if evidence.get("status")!="pass" or not evidence.get("oversize_pre_request_rejected"):
                    raise ValueError("Prior synthetic gate missing or failed")
                old_meta=json.loads((a.private_root.resolve()/"smoke"/"provenance.json").read_text())
                for key in ("environment","browser","privacy","frontend_js_sha256","harness_sha256","harness_commit","summary_sha256","browser_install_receipt_sha256","amendment_sha256"):
                    if old_meta[key]!=provenance[key]:raise ValueError("Smoke provenance mismatch")
                if a.mode=="test":check_validation_gate(a,provenance)
                evaluate(a,scanner,provenance)
        finally:
            browser.close()

if __name__=="__main__":main()


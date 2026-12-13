"""Run actual page, DOM inputs, SVG updates in Chromium; only delayed File.text() is controlled."""
from pathlib import Path
import argparse
import re
import subprocess
import tempfile

HARNESS = r"""
<script>
(async()=>{
 const file=document.getElementById('file'),
       name=document.getElementById('name'),
       preview=document.getElementById('preview'),
       status=document.getElementById('status');
 const results={};
 function pick(resolveLater=true){
   const dt=new DataTransfer();
   let resolve,reject;
   if(resolveLater){
     const entry=new File(['none'],'same.json',{type:'application/json'});
     const promise=new Promise((ok,fail)=>{resolve=ok;reject=fail;});
     Object.defineProperty(entry,'text',{value:()=>promise});
     dt.items.add(entry);
   }
   file.files=dt.files;
   file.dispatchEvent(new Event('change',{bubbles:true}));
   return {resolve,reject};
 }
 const flush=async()=>{await Promise.resolve();await Promise.resolve()};
 const success=(label)=>JSON.stringify({name:label});
 const present=(label)=>name.value===label&&preview.querySelector('svg').textContent.includes(label);
 try {
   let a=pick(), b=pick();
   b.resolve(success('ModernCrest')); await flush();
   a.resolve(success('AncientCrest')); await flush();
   results.stale_success=present('ModernCrest');
   a=pick(); b=pick();
   b.resolve(success('BrightCrest')); await flush();
   a.reject(new Error('stale failure')); await flush();
   results.stale_error=present('BrightCrest')&&!status.textContent.includes('stale failure');
   a=pick(); b=pick();
   b.reject(new Error('latest failure')); await flush();
   a.resolve(success('DiscardedCrest')); await flush();
   results.latest_failure=present('BrightCrest')&&status.textContent.includes('latest failure');
   a=pick();
   results.clears_before_read=file.value===''; 
   pick(false); // canceled/native empty-selection equivalent
   a.resolve(success('KeptCrest')); await flush();
   results.empty_preserves_pending=present('KeptCrest')&&!status.textContent.includes('読み込めません');
 } catch(error) { results.unexpected=String(error); }
 const result=document.createElement('pre');
 result.id='import-test-result';
 result.textContent=JSON.stringify(results);
 document.body.append(result);
})()
</script>
"""

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("chromium",type=Path)
    ap.add_argument("page",type=Path,nargs="?",default=Path(__file__).with_name("index.html"))
    args=ap.parse_args()
    html=args.page.read_text(encoding="utf-8")
    assert html.count("</body>")==1
    with tempfile.TemporaryDirectory() as d:
        doc=Path(d)/"case.html"
        doc.write_text(html.replace("</body>",HARNESS+"</body>"),encoding="utf-8")
        proc=subprocess.run([str(args.chromium),"--no-sandbox","--disable-gpu",
            "--headless","--disable-dev-shm-usage","--dump-dom","--virtual-time-budget=5000",
            "--user-data-dir="+str(Path(d)/"profile"),doc.as_uri()],
            text=True,capture_output=True,timeout=35,check=True)
        m=re.search(r'<pre id="import-test-result">([^<]*)</pre>',proc.stdout)
        assert m, proc.stderr
        import json
        result=json.loads(m[1])
        print(args.page,result)
        cases={"stale_success","stale_error","latest_failure","clears_before_read","empty_preserves_pending"}
        raise SystemExit(0 if set(result)==cases and all(result.values()) else 1)

if __name__=="__main__":
    main()

"""Streamlit dashboard for StegoScope. Run: streamlit run app.py"""
from pathlib import Path
import io

import pandas as pd
import streamlit as st
from PIL import Image
from stegoscope.analyzer import analyze_image, MAX_FILE_BYTES, MAX_FILES, MAX_PIXELS
from stegoscope.report import report_csv, report_json

BASE=Path(__file__).resolve().parent
MAX_BATCH_BYTES=250*1024*1024

st.set_page_config(page_title="StegoScope | Image Forensics",page_icon="🔎",layout="wide")
st.markdown("""
<style>
[data-testid="stHeader"] { background: transparent; }
[data-testid="stAppViewContainer"] { background: #0b111c; }
[data-testid="stSidebar"] { background: #121b2a; }
.block-container { padding-top: 2rem; padding-bottom: 2rem; max-width: 1400px; }
[data-testid="stMetric"] { background: #121b2a; border: 1px solid #29394b; border-radius: 12px; padding: 17px; }
[data-testid="stFileUploaderDropzone"] { border: 1px dashed #436477; border-radius: 10px; }
h1 { letter-spacing: -1.3px; }
</style>
""",unsafe_allow_html=True)

if "analysis_results" not in st.session_state: st.session_state.analysis_results=[]
if "preview_images" not in st.session_state: st.session_state.preview_images=[]
if "source_label" not in st.session_state: st.session_state.source_label=""
if "batch_notes" not in st.session_state: st.session_state.batch_notes=[]

def thumbnail(data):
    """Create a small preview; original images are not kept in session results."""
    try:
        with Image.open(io.BytesIO(data)) as im:
            if im.width*im.height>MAX_PIXELS: return None
            im.thumbnail((650,400))
            out=io.BytesIO()
            im.convert("RGB").save(out,format="JPEG",quality=88)
            return out.getvalue()
    except Exception:
        return None

def run_scan(files,deep,label):
    progress=st.progress(0,text="Preparing batch…")
    results,previews,notes=[],[],[]
    total=0
    files=list(files)
    if len(files)>MAX_FILES:
        notes.append(f"Only the first {MAX_FILES} images were considered.")
    for i,(name,read_data) in enumerate(files[:MAX_FILES]):
        data=read_data()
        total+=len(data)
        if total>MAX_BATCH_BYTES:
            notes.append("250 MiB batch budget reached. Remaining images were not processed.")
            break
        try:
            result=analyze_image(data,name,deep)
        except Exception as exc:
            result={"filename":name,"status":"Error","signal":None,"reason":str(exc),"metadata":[],"candidates":[],"warnings":[]}
        results.append(result)
        previews.append(thumbnail(data) if len(data)<=MAX_FILE_BYTES else None)
        progress.progress((i+1)/min(len(files),MAX_FILES),text=f"Analyzed {i+1} of {min(len(files),MAX_FILES)} images")
    progress.empty()
    st.session_state.analysis_results=results
    st.session_state.preview_images=previews
    st.session_state.source_label=label
    st.session_state.batch_notes=notes

def fmt_size(n):
    if n is None:return "—"
    return f"{n/1024/1024:.1f} MiB" if n>=1024**2 else f"{n/1024:.1f} KiB" if n>=1024 else f"{n} B"

def show_text(label,text):
    st.caption(label)
    st.code(text, language="text", wrap_lines=True)

with st.sidebar:
    st.title("StegoScope")
    st.caption("Python image forensics")
    st.divider()
    st.subheader("Scan method")
    mode=st.radio("Choose depth",["Standard","Extended"],
                  help="Standard: RGB and individual color channels. Extended: additional orders, alpha, bit plane 1 and reversed bit ordering.")
    st.write("**Standard** — RGB/R/G/B LSB")
    st.write("**Extended** — 7 channel layouts, 2 bit planes, both bit orders")
    st.divider()
    st.info("When run locally, processing takes place on your machine. If hosted, images are uploaded to that server.",icon="ℹ️")
    st.caption("Use only images you are authorized to inspect. Reports may contain sensitive text.")
    if st.button("Clear session results",use_container_width=True):
        st.session_state.analysis_results=[]
        st.session_state.preview_images=[]
        st.session_state.source_label=""
        st.session_state.batch_notes=[]
        st.rerun()

st.caption("STEGANALYSIS WORKBENCH")
st.title("Image inspection")
st.write("Analyze multiple images, recover supported hidden payloads, and investigate possible encodings or encryption envelopes.")

results=st.session_state.analysis_results
metrics=st.columns(4)
metrics[0].metric("Images scanned",len(results))
metrics[1].metric("Payload candidates",sum(r["status"]=="Payload candidate found" for r in results))
metrics[2].metric("Review suggested",sum(r["status"]=="Review suggested" for r in results))
metrics[3].metric("Metadata findings",sum(bool(r.get("metadata")) for r in results))

with st.container(border=True):
    st.subheader("Upload image batch")
    uploaded=st.file_uploader("Upload PNG, BMP, JPG, WebP or GIF",type=["png","bmp","jpg","jpeg","webp","gif"],accept_multiple_files=True,
                             help="Up to 100 images; 40 MiB per image, 250 MiB analyzed per batch.")
    scan_col,demo_col=st.columns([2,1])
    scan=scan_col.button("Analyze batch",type="primary",disabled=not uploaded,use_container_width=True)
    demo=demo_col.button("Analyze demo images",use_container_width=True)
    if uploaded:
        st.caption(f"{len(uploaded)} file(s) selected · {fmt_size(sum(f.size for f in uploaded))}")
    if scan:
        run_scan(((f.name,f.getvalue) for f in uploaded),mode=="Extended","Uploaded images")
        st.rerun()
    if demo:
        samples=sorted((BASE/"samples").glob("*.png"))
        run_scan(((p.name,p.read_bytes) for p in samples),mode=="Extended","Demo images")
        st.rerun()

for note in st.session_state.batch_notes:
    st.warning(note)

if not results:
    st.info("Upload a batch or run the five demonstration images to view findings.")
else:
    st.subheader("Scan results")
    st.caption(f"{st.session_state.source_label} · {len(results)} image(s) · signal is a heuristic score, not a probability")
    left,right=st.columns([1,1])
    status_filter=left.selectbox("Filter result",["All","Payload candidate found","Review suggested","Metadata text found","No supported payload found","Limited inspection","Error"])
    query=right.text_input("Search file name")
    selected_indexes=[i for i,r in enumerate(results) if (status_filter=="All" or r["status"]==status_filter) and query.lower() in r["filename"].lower()]
    table=[]
    for i in selected_indexes:
        r=results[i]
        c=r.get("candidates",[])
        table.append({"Image":r["filename"],"Format":r.get("format","—"),"Finding":r["status"],
                      "Signal / 100":r.get("signal"),"Payload type":c[0]["kind"] if c else ("Metadata text" if r.get("metadata") else "—"),
                      "Dimensions":" × ".join(map(str,r.get("dimensions") or [])) or "—"})
    st.dataframe(pd.DataFrame(table,columns=["Image","Format","Finding","Signal / 100","Payload type","Dimensions"]),
                 hide_index=True,use_container_width=True,
                 column_config={"Signal / 100":st.column_config.ProgressColumn("Signal / 100",min_value=0,max_value=100,format="%d")})
    e1,e2=st.columns(2)
    e1.download_button("Download CSV report",report_csv(results).encode("utf-8-sig"),"stegoscope-report.csv","text/csv",use_container_width=True)
    e2.download_button("Download JSON evidence",report_json(results),"stegoscope-report.json","application/json",use_container_width=True)
    st.divider()
    if selected_indexes:
        st.subheader("Inspect a selected image")
        default=next((j for j,i in enumerate(selected_indexes) if results[i].get("candidates")),0)
        i=st.selectbox("Select image",selected_indexes,index=default,format_func=lambda j:f"{results[j]['filename']} — {results[j]['status']}")
        r=results[i]
        view,evidence=st.columns([1,2],gap="large")
        with view:
            st.text(r["filename"])
            prev=st.session_state.preview_images[i]
            if prev:st.image(prev,use_container_width=True)
            st.caption(f"{r.get('format','—')} · {fmt_size(r.get('file_bytes'))} · {r.get('scan_mode','—')} scan")
            st.metric("Heuristic signal",f"{r['signal']}/100" if r.get("signal") is not None else "N/A")
            stats=r.get("stats")
            if stats:
                st.write("**LSB statistics**")
                st.dataframe(pd.DataFrame([
                    ["Sampled channel values",f"{stats['samples']:,}"],
                    ["LSB ones",f"{stats['ones_ratio']:.2%}" if stats["ones_ratio"] is not None else "—"],
                    ["Bit transitions",f"{stats['transition_ratio']:.2%}" if stats["transition_ratio"] is not None else "—"],
                    ["Pair chi-square per group",f"{stats['pair_chi_per_group']:.3f}" if stats["pair_chi_per_group"] is not None else "—"],
                ],columns=["Statistic","Value"]),hide_index=True,use_container_width=True)
            if r.get("sha256"):
                with st.expander("SHA-256 file fingerprint"):
                    st.code(r["sha256"],language="text")
        with evidence:
            if r["status"]=="Payload candidate found":st.success(r["status"])
            elif r["status"]=="Error":st.error(r["status"])
            elif r["status"] in ("Review suggested","Limited inspection"):st.warning(r["status"])
            else:st.info(r["status"])
            st.text(r.get("reason",""))
            for warning in r.get("warnings",[]):st.warning(warning)
            ptab,mtab=st.tabs([f"Payload candidates ({len(r.get('candidates',[]))})",f"Standard metadata ({len(r.get('metadata',[]))})"])
            with ptab:
                if not r.get("candidates"):st.caption("No supported payload candidate recovered.")
                for j,c in enumerate(r.get("candidates",[])):
                    with st.expander(f"{c['confidence']} confidence — {c['kind']}",expanded=j==0):
                        st.text(c["source"])
                        st.caption(f"{c['framing']} · {fmt_size(c['byte_count'])}")
                        st.write(c["rationale"])
                        st.write(c["note"])
                        st.caption(f"Shannon entropy: {c['entropy']:.2f} bits per byte · descriptive only")
                        if "text" in c:show_text("Recovered text",c["text"])
                        if c.get("decoded_text") is not None:show_text("Decoded content / token header",c["decoded_text"])
                        if c.get("hex_preview") or c.get("decoded_hex"):show_text("Binary preview (hex)",c.get("hex_preview",c.get("decoded_hex")))
                        if "text" in c or "decoded_text" in c:
                            st.download_button("Download recovered text",c.get("text",c.get("decoded_text","")),f"image-{i+1}-candidate-{j+1}.txt","text/plain",key=f"text-{i}-{j}")
                        if c.get("decoded_text") is not None:
                            st.download_button("Download decoded content",c["decoded_text"],f"image-{i+1}-candidate-{j+1}-decoded.txt","text/plain",key=f"decoded-{i}-{j}")
            with mtab:
                st.caption("Text in normal metadata fields is not evidence by itself that a covert payload is present.")
                for m in r.get("metadata",[]):
                    st.text(m["key"])
                    st.caption(f"{m['source']} · {m['classification']}")
                    show_text("Metadata value",m["text"])
                    if m.get("decoded_text"):show_text("Decoded content",m["decoded_text"])
                if not r.get("metadata"):st.caption("No supported textual metadata found.")
        st.divider()

with st.expander("Methodology and limitations",expanded=False):
    st.markdown("""
- **Pixel detection:** PNG/BMP, contiguous bit streams from the first pixel, 32-bit byte/bit length prefixes and selected end markers.
- **Container inspection:** PNG textual chunks, JPEG comments, readable or binary bytes after supported file end markers.
- **Classification:** plain text, Base64, hex, URL encoding, recognizable JWT/JWE, OpenPGP and OpenSSL envelopes, compression signatures and high entropy.
- **No finding is not proof of a clean image.** JPEG DCT, keyed/scattered placement, unknown framing and arbitrary encrypted payloads are not comprehensively supported.
- Standard metadata is reported separately. Scores are qualitative indicators, not probabilities. Neither cipher algorithms nor passwords can reliably be inferred from opaque data alone.
- Limits: 40 MiB per image, 20 million pixels for pixel extraction, up to 128 KiB per candidate stream and 250 MiB per batch.
""")

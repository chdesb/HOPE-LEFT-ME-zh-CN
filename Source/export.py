"""Build and validate the translation. Read-only originals; output is not installed."""
from pathlib import Path
import argparse,hashlib,json,re
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mapping",type=Path,required=True,help="placeholder and markup index")
    parser.add_argument("--translation",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True,help="staging .tra output; do not point at installed game")
    args=parser.parse_args()
    src=json.loads(args.mapping.read_text(encoding="utf-8"))
    merged=json.loads(args.translation.read_text(encoding="utf-8"))
    keys=[f"L{i:03}" for i in range(1,639)]
    assert [x["row_id"] for x in src]==keys and set(merged)==set(keys)
    for row in src:
        k=row["row_id"]; s=merged[k]
        assert s.strip() and not any(c in s for c in ("\r","\n","\ufeff","\ufffd","\x00")),(k,"invalid text")
        assert re.findall(r"<[^<>\r\n]+>",s)==row["source_markup"],(k,"markup")
        for sym in ("@","Noir"):assert s.count(sym)==row["english"].count(sym),(k,sym)
        assert not re.search(r"[\u3040-\u30ff]",s),(k,"unexpected kana")
    raw="\r\n".join(merged[k] for k in keys).encode("utf-8")
    assert raw.count(b"\r\n")==637 and not raw.endswith(b"\n") and not raw.startswith(b"\xef\xbb\xbf")
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_bytes(raw)
    print(hashlib.sha256(raw).hexdigest(),len(keys),"rows")
if __name__=="__main__":main()

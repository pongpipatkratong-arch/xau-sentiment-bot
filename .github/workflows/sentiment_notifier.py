import os, re, requests
from datetime import datetime, timezone
from pytz import timezone as tz

WEBHOOK = os.environ["WEBHOOK_URL"]

SOURCES = {
    "Myfxbook": "https://www.myfxbook.com/community/outlook/XAUUSD",
    "FXSSI": "https://fxssi.com/tools/current-ratio",
    "IG": "https://www.ig.com/en/commodities/markets-commodities/gold",
    "FCS": "https://forexclientsentiment.com/instrument/gold",
}

UA = {"User-Agent":"Mozilla/5.0"}

def fetch(url):
    try:
        r = requests.get(url, headers=UA, timeout=18)
        r.raise_for_status()
        return r.text
    except:
        return None

PATS = [
    (r"(Long|Buy)\D{0,12}(\d{1,3})\s*%", r"(Short|Sell)\D{0,12}(\d{1,3})\s*%"),
    (r"(Buyer|Buyers)\D{0,12}(\d{1,3})\s*%", r"(Seller|Sellers)\D{0,12}(\d{1,3})\s*%"),
]

def parse_pair(text):
    if not text: return None
    t = re.sub(r"\s+", " ", text)
    for p1,p2 in PATS:
        m1, m2 = re.search(p1, t, re.I), re.search(p2, t, re.I)
        if m1 and m2:
            try:
                b, s = int(m1.group(2)), int(m2.group(2))
                if 0 <= b <= 100 and 0 <= s <= 100:
                    return b,s
            except: pass
    return None

def collect():
    return {k: parse_pair(fetch(v)) for k,v in SOURCES.items()}

def average(pairs):
    if not pairs: return None
    b = round(sum(x for x,_ in pairs)/len(pairs),1)
    s = round(sum(y for _,y in pairs)/len(pairs),1)
    return b,s

def th_now():
    return datetime.now(timezone.utc).astimezone(tz("Asia/Bangkok")).strftime("%Y-%m-%d %H:%M")

def build_message(results):
    lines=[f"**XAU/USD Sentiment — {th_now()} (TH)**"]
    nums=[]
    for k in ["Myfxbook","FXSSI","IG","FCS"]:
        v=results.get(k)
        if v: 
            lines.append(f"{k}: {v[0]}% / {v[1]}%"); nums.append(v)
        else: 
            lines.append(f"{k}: N/A")
    if len(nums)>=2:
        a=average(nums)
        lines.append(f"**Average:** {a[0]}% / {a[1]}%")
    lines.append("\n**Sources:** "+" • ".join(f"[{k}]({SOURCES[k]})" for k in SOURCES))
    return "\n".join(lines)

def post(msg):
    r=requests.post(WEBHOOK,json={"content":msg}); r.raise_for_status()

if __name__=="__main__":
    post(build_message(collect()))

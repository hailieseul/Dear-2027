import streamlit as st
import sqlite3, os, json, hashlib, hmac, secrets, html
from contextlib import contextmanager
st.set_page_config(page_title="Dear, 2027.",page_icon="🌿",layout="wide")
st.markdown("""<style>
.stApp{background:#f6f5ef;color:#34463a} h1,h2,h3{color:#34463a} h1{font-family:Georgia,serif;font-size:3.4rem;letter-spacing:-2px}
[data-testid="stMetric"]{background:#fff;border:1px solid #dfe3d9;padding:12px;border-radius:12px}
.life-map{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.life-cell{padding:12px 6px;min-height:110px;border-radius:8px;text-align:center;overflow-wrap:anywhere;font-size:13px;display:flex;flex-direction:column;justify-content:center}.life-cell strong{font-size:14px;margin-bottom:5px}
</style>""",unsafe_allow_html=True)
AREAS=["커리어","돈·자산","건강·외모","연애·결혼","가족·친구","자기계발","취미·여행","마음·일상"]
COLORS=["#e8dfd0","#dce8d5","#dcebe5","#f0dfe1","#e5e0ed","#f1e9d2","#dce7ef","#e7e9df"]
ICONS=["💼","💰","🌿","♡","👥","📚","✈","☕"]
WHEN=["미정","1분기","2분기","3분기","4분기","연중 꾸준히"]
try:
    DATABASE_URL=st.secrets.get("DATABASE_URL","")
except Exception:
    DATABASE_URL=os.getenv("DATABASE_URL","")
@contextmanager
def db():
    if DATABASE_URL:
        import psycopg
        c=psycopg.connect(DATABASE_URL)
    else:
        c=sqlite3.connect("dear2027.db",timeout=20)
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()
def query(c,sql,args=()):
    return c.execute(sql.replace("?", "%s") if DATABASE_URL else sql,args)
@st.cache_resource
def init():
    with db() as c:
        query(c,"CREATE TABLE IF NOT EXISTS rooms (code TEXT PRIMARY KEY)")
        query(c,"CREATE TABLE IF NOT EXISTS members (room TEXT NOT NULL, nickname TEXT NOT NULL, salt TEXT NOT NULL, password TEXT NOT NULL, plan TEXT NOT NULL, PRIMARY KEY(room,nickname))")
    return True
def blank():
    return {"theme":"","words":"","bucket":"","areas":[{"name":n,"goal":"","target":"","when":"미정","actions":["","",""],"done":[False,False,False]} for n in AREAS]}
def digest(p,s):
    return hashlib.pbkdf2_hmac("sha256",p.encode(),bytes.fromhex(s),600000).hex()
def read_plan(room,name):
    with db() as c:
        row=query(c,"SELECT plan FROM members WHERE room=? AND nickname=?",(room,name)).fetchone()
    return json.loads(row[0]) if row else blank()
def save_plan(p):
    room,name=st.session_state.identity
    with db() as c:
        query(c,"UPDATE members SET plan=? WHERE room=? AND nickname=?",(json.dumps(p,ensure_ascii=False),room,name))
def join(mode,room,name,pwd):
    if not name or len(name)>40 or len(pwd)<8 or len(pwd)>200:
        raise ValueError("닉네임은 1~40자, 비밀번호는 8~200자로 입력해 주세요.")
    with db() as c:
        if mode=="새 모임 만들기":
            room=secrets.token_urlsafe(18)
            query(c,"INSERT INTO rooms(code) VALUES(?)",(room,))
        elif not query(c,"SELECT code FROM rooms WHERE code=?",(room,)).fetchone():
            raise ValueError("초대 코드를 확인해 주세요.")
        row=query(c,"SELECT salt,password FROM members WHERE room=? AND nickname=?",(room,name)).fetchone()
        if mode=="로그인":
            if not row or not hmac.compare_digest(digest(pwd,row[0]),row[1]):
                raise ValueError("닉네임 또는 비밀번호를 확인해 주세요.")
        else:
            if row: raise ValueError("이미 사용 중인 닉네임입니다.")
            salt=secrets.token_hex(16)
            query(c,"INSERT INTO members(room,nickname,salt,password,plan) VALUES(?,?,?,?,?)",(room,name,salt,digest(pwd,salt),json.dumps(blank(),ensure_ascii=False)))
    st.session_state.identity=(room,name)
def all_plans(room):
    with db() as c:
        rows=query(c,"SELECT nickname,plan FROM members WHERE room=? ORDER BY nickname",(room,)).fetchall()
    return [(n,json.loads(p)) for n,p in rows]
def count(p):
    return sum(bool(a["goal"].strip()) for a in p["areas"])
def esc(x):
    return html.escape(str(x))
try:
    init()
except Exception:
    st.error("데이터베이스 연결에 실패했습니다. 관리자에게 문의하세요.")
    st.stop()
st.caption("LIFE DESIGN WORKSHOP · 2027")
st.title("Dear, 2027.")
st.write("Our next chapter, together.")
if not DATABASE_URL:
    st.warning("임시 저장 모드: 친구끼리 접속할 수 있지만 서버 재시작·재배포 시 기록이 사라질 수 있습니다. 장기 저장에는 DATABASE_URL 설정이 필요합니다.")
if "identity" not in st.session_state:
    mode=st.radio("시작하기",["새 모임 만들기","친구 모임 참가","로그인"],horizontal=True)
    with st.form("join"):
        room=st.text_input("초대 코드",value=st.query_params.get("room","")) if mode!="새 모임 만들기" else ""
        name=st.text_input("닉네임",max_chars=40)
        pwd=st.text_input("비밀번호 (8자 이상)",type="password",max_chars=200)
        st.caption("같은 모임의 참가자들은 서로의 계획을 볼 수 있어요. 민감한 정보는 입력하지 마세요.")
        submit=st.form_submit_button("시작하기",type="primary")
    if submit:
        try:
            join(mode,room.strip(),name.strip(),pwd)
            st.rerun()
        except ValueError as e: st.error(str(e))
        except Exception: st.error("가입 또는 로그인에 실패했습니다. 다시 시도해 주세요.")
    st.stop()
room,name=st.session_state.identity
p=read_plan(room,name)
with st.expander("친구 초대 · "+name):
    st.write("같은 웹앱 주소와 초대 코드를 친구에게 공유하세요.")
    st.code(room,language=None)
    if st.button("로그아웃"):
        st.session_state.clear()
        st.rerun()
page=st.radio("메뉴",["MY PLAN","MY 2027","OUR 2027","BUCKET LIST"],horizontal=True,label_visibility="collapsed")
def dashboard(n,p,own=False):
    st.subheader(n+"’s 2027")
    st.markdown('<div style="background:#3d5947;color:white;padding:20px;border-radius:12px"><small>MY NORTH STAR</small><h2 style="color:white;overflow-wrap:anywhere">'+esc(p["theme"] or "나의 새로운 1년")+'</h2>'+esc(p["words"])+'</div>',unsafe_allow_html=True)
    acts=[d for a in p["areas"] for x,d in zip(a["actions"],a["done"]) if x.strip()]
    c=st.columns(3);c[0].metric("목표",str(count(p))+"/8");c[1].metric("실행 계획",len(acts));c[2].metric("체크율",str(round(100*sum(acts)/len(acts)) if acts else 0)+"%")
    st.subheader("My Life Map")
    cells=[]
    for i in [0,1,2,3,-1,4,5,6,7]:
        if i<0: cells.append('<div class="life-cell" style="background:#3d5947;color:white"><strong>MY 2027</strong>'+esc(p["theme"] or "나의 중심 목표")+'</div>')
        else:
            a=p["areas"][i];cells.append('<div class="life-cell" style="background:'+COLORS[i]+'">'+ICONS[i]+'<strong>'+esc(a["name"])+'</strong>'+esc(a["goal"] or "미작성")+'</div>')
    st.markdown('<div class="life-map">'+''.join(cells)+'</div>',unsafe_allow_html=True)
    st.subheader("Goals & Actions")
    for i,a in enumerate(p["areas"]):
        with st.container(border=True):
            st.caption(ICONS[i]+" "+a["name"]+" · "+a["when"])
            st.write(a["goal"] or "미작성")
            if a["target"]: st.write("TARGET · "+a["target"])
            for j,x in enumerate(a["actions"]):
                if not x.strip(): continue
                if own:
                    v=st.checkbox(x,value=a["done"][j],key=f"check_{room}_{n}_{i}_{j}_{hashlib.sha256(x.encode()).hexdigest()[:10]}")
                    if v!=a["done"][j]:
                        a["done"][j]=v;save_plan(p);st.rerun()
                else: st.write(("✓ " if a["done"][j] else "○ ")+x)
    st.subheader("2027 Timeline")
    for q in WHEN[1:]:
        goals=[a["name"]+" · "+a["goal"] for a in p["areas"] if a["when"]==q and a["goal"].strip()]
        if goals:
            with st.container(border=True):
                st.caption(q)
                for g in goals: st.write(g)
if page=="MY PLAN":
    st.progress(count(p)/8,text=f"{count(p)} / 8 분야 목표 작성")
    with st.form("vision"):
        theme=st.text_area("2027년 중심 목표",p["theme"],max_chars=500)
        words=st.text_input("올해의 키워드",p["words"],max_chars=120)
        if st.form_submit_button("비전 저장",type="primary"):
            p["theme"]=theme;p["words"]=words;save_plan(p);st.rerun()
    i=st.selectbox("작성할 분야",range(8),format_func=lambda i:ICONS[i]+" "+p["areas"][i]["name"]+(" ✓" if p["areas"][i]["goal"] else ""))
    a=p["areas"][i]
    with st.form("area_"+str(i)):
        an=st.text_input("분야 이름",a["name"],max_chars=40)
        goal=st.text_area("GOAL · 이루고 싶은 목표",a["goal"],max_chars=500)
        target=st.text_area("TARGET · 달성 기준",a["target"],max_chars=500)
        when=st.selectbox("WHEN · 목표 시점",WHEN,index=WHEN.index(a["when"]))
        st.caption("HOW · 실행 방법 1~3개")
        actions=[st.text_input("Action "+str(j+1),x,max_chars=300) for j,x in enumerate(a["actions"])]
        if st.form_submit_button("이 분야 저장",type="primary"):
            a.update(name=an.strip() or AREAS[i],goal=goal,target=target,when=when,done=[d if x==old else False for d,x,old in zip(a["done"],actions,a["actions"])],actions=actions)
            save_plan(p);st.rerun()
elif page=="MY 2027":
    dashboard(name,p,True)
elif page=="OUR 2027":
    friends=all_plans(room)
    st.subheader("Our 2027")
    c=st.columns(2);c[0].metric("참가자",len(friends));c[1].metric("우리의 목표",sum(count(x) for _,x in friends))
    st.button("새로고침")
    for n,x in friends:
        with st.container(border=True):
            st.caption(n+" · "+str(count(x))+"/8")
            st.write(x["theme"] or "목표 작성 중")
    chosen=st.selectbox("친구의 대시보드 보기",[n for n,_ in friends])
    dashboard(chosen,dict(friends)[chosen])
    st.subheader("우리의 목표 비교")
    st.dataframe([{"분야":a,**{n:x["areas"][i]["goal"] for n,x in friends}} for i,a in enumerate(AREAS)],hide_index=True,use_container_width=True)
else:
    st.subheader("Our Bucket List")
    with st.form("bucket"):
        bucket=st.text_area("친구들과 함께 하고 싶은 것",p["bucket"],max_chars=1000)
        if st.form_submit_button("저장",type="primary"):
            p["bucket"]=bucket;save_plan(p);st.rerun()
    for n,x in all_plans(room):
        if x["bucket"].strip():
            with st.container(border=True):
                st.caption(n);st.write(x["bucket"])

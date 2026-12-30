"""Saving and the manager's check, against a private repository made up on this disk."""
import os,sys,subprocess as sp,shutil,json,importlib
W=os.environ["T"]; shutil.rmtree(W,ignore_errors=True); os.makedirs(W)
sh=lambda c:sp.run(c,shell=True,cwd=W,check=True,capture_output=True,text=True).stdout
sh("git init -q --bare r.git && git clone -q r.git s 2>/dev/null; cd s && git checkout -q -b ai4-record && mkdir ai4 && echo x>ai4/README.md && git add . && git commit -qm a && git push -q origin ai4-record && git checkout -q -b ai4-manager && git rm -rq ai4 && mkdir manager && echo x>manager/README.md && git add . && git commit -qm b && git push -q origin ai4-manager")
sys.path.insert(0,"ai4"); import save as V, check as K, record as R, gate as G
V.URL=W+"/r.git"[:-4]+".git"; V.URL=W+"/r"; os.symlink(W+"/r.git",W+"/r"); V.PRIVATE=W+"/p"; K.COPY=W+"/c"; K.SEEN=W+"/seen.jsonl"
mine,copy=W+"/p/ai4/record",W+"/c/ai4/record"
def s(who="ai4"):
    try: return V.save(who)
    except V.Stop as e: return "STOPPED: "+str(e).replace(W,"")[:110]
def g():
    R.FOLDER=copy
    try: r=K.get(broker=False)
    except V.Stop as e: r=["STOP "+str(e)[:150]]
    R.FOLDER=mine; return [x.replace(W,"") for x in r] or "no fault"
import io,contextlib
def q(f,*a):
    with contextlib.redirect_stdout(io.StringIO()): return f(*a)
print("first save",s()); R.FOLDER=mine
import hashlib; os.makedirs(mine+"/pictures"); open(mine+"/pictures/a.png","wb").write(b"\x00pic"); 
R.add("looks",symbol="QQQ",price=1,picture="a.png",fingerprint=hashlib.sha256(b"\x00pic").hexdigest()); R.add("ideas",name="a",source="def decide(bars,p,b):\n    return {'side':1,'stop':.5} if len(bars)==30 and not p else None\n",code="x",guess="g")
os.makedirs(W+"/p/ai4/ideas"); I=lambda n,x:open(W+"/p/ai4/ideas/"+n,"w").write(x); I("a.py","def decide(bars,p,b):\n    return {'side':1,'stop':.5} if len(bars)==30 and not p else None\n"); I("b.py","")
print("save",s(),"| manager:",q(g))
R.add("ideas",name="b",source="",code="y",guess="g"); print("grow",s(),"| manager:",q(g))
f=mine+"/ideas.jsonl"; o=open(f).read(); open(f,"w").write(o.replace('"a"','"z"')); print("changed line:",s()); open(f,"w").write(o)
open(f,"w").write("".join(o.splitlines(1)[:1])); print("removed line:",s()); open(f,"w").write(o)
open(mine+"/pictures/a.png","wb").write(b"\x00other"); print("changed picture:",s()); open(mine+"/pictures/a.png","wb").write(b"\x00pic")
os.remove(mine+"/pictures/a.png"); print("removed picture:",s()); open(mine+"/pictures/a.png","wb").write(b"\x00pic")
open(W+"/p/ai4/x.sh","w").write("x"); print("strange file:",s()); os.remove(W+"/p/ai4/x.sh")
open(W+"/p/other.md","w").write("x"); print("outside:",s()); os.remove(W+"/p/other.md"); print("clean again:",s(),"|",q(g))
I("a.py","other"); print("rules file edited after the test:",s(),"|",q(g)); I("a.py","def decide(bars,p,b):\n    return {'side':1,'stop':.5} if len(bars)==30 and not p else None\n"); print("put back:",s(),"|",q(g))
# somebody goes round the save program
open(f,"w").write(o.replace('"a"','"z"')); sh("cd p && git commit -qam cheat && git push -q"); print("cheat by hand, manager:",q(g))
open(f,"w").write(o); sh("cd p && git commit -qam hide && git push -q"); print("then hidden again, manager:",q(g))
sh("cd p && git reset -q --hard HEAD~2 && git push -qf origin ai4-record"); shutil.rmtree(W+"/c"); print("history rewritten AND the manager's copy fresh:",q(g))
print("wrong address:",(sh("cd p && git remote set-url origin https://github.com/x/y"),s())[1])
# the consultant puts new tests on the manager's branch while the manager has work of its own
V.PRIVATE=W+"/m"; print("manager's first save:",V.save("manager")); os.makedirs(W+"/m/manager/record"); open(W+"/m/manager/record/exams.jsonl","w").write("1\n")
sh("git clone -q --single-branch -b ai4-manager r.git k && cd k && mkdir manager/exams && echo q>manager/exams/t.json && git add . && git commit -qm tests && git push -q")
print("own work beside new tests:",V.save("manager"),"| the new test is there:",os.path.exists(W+"/m/manager/exams/t.json"),"| nothing lost on the branch:",sh("git -C r.git ls-tree -r --name-only ai4-manager").split()==["manager/README.md","manager/exams/t.json","manager/record/exams.jsonl"])
sh("cd k && git pull -q && echo 9>manager/record/exams.jsonl && git commit -qam x && git push -q"); open(W+"/m/manager/record/exams.jsonl","a").write("2\n")
print("both changed one file:",s("manager"),"| own line still there:",open(W+"/m/manager/record/exams.jsonl").read()=="1\n2\n")

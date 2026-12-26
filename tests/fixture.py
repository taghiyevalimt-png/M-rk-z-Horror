"""Тестовая серия вместо настоящих: проверки движка не зависят от того, какие серии выходят. put(папка_копии_игры)"""
import json,os,shutil,subprocess,sys,wave
HERE=os.path.dirname(os.path.abspath(__file__));F=os.path.join(HERE,'fixture')
def sound(path):
    """шум вместо шёпота рассказчика, гудение вместо остальных голосов, громкость по строке e"""
    import numpy as np
    V=json.load(open(F+'/vo.json'));R=24000;n=int((max(v['o']+v['d'] for v in V.values())+.6)*R);y=np.zeros(n);g=np.random.default_rng(1)
    for v in V.values():
        a=int(v['o']*R);m=int(v['d']*R);t=np.arange(m)/R;E=np.array([int(c) for c in v['e']])/9
        k=np.minimum((t*25).astype(int),len(E)-1);z=g.standard_normal(m)*.25 if v['k']=='n' else ((t*170)%1-.5)*.7
        y[a:a+m]+=z[:n-a]*E[k]
    w=wave.open(path+'.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(R);w.writeframes((np.clip(y,-1,1)*32000).astype('<i2').tobytes());w.close()
    subprocess.run(['ffmpeg','-v','error','-y','-i',path+'.wav','-b:a','96k',path],check=True);os.remove(path+'.wav')
def put(c):
    for d in('episodes','ep','old'):
        for x in os.listdir(c+'/'+d) if os.path.isdir(c+'/'+d) else []:
            p=f'{c}/{d}/{x}'
            if d=='old' and x.startswith('game-'):continue
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    e=c+'/episodes/001';os.makedirs(e);shutil.copy(F+'/story.js',e);shutil.copy(F+'/vo.json',e);sound(e+'/vo.mp3')
    subprocess.run([sys.executable,c+'/tools/pack.py'],check=True,stdout=subprocess.DEVNULL)

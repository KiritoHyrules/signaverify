"""Smoke real de dependencias. No abre CEDAR ni genera métricas del estudio."""
import sys
import argparse
import importlib.metadata as md
import json

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--analytics-only",action="store_true"); args=parser.parse_args()
    import numpy as np
    import pandas as pd
    import cv2
    import sklearn
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    from sklearn.linear_model import LogisticRegression
    # Trazos geométricos de prueba; no firmas humanas.
    a=np.zeros((160,320),np.uint8)
    cv2.rectangle(a,(20,20),(120,100),255,2)
    cv2.circle(a,(200,70),30,255,3)
    descriptors={}
    for name,det in [('SIFT',cv2.SIFT_create()),('ORB',cv2.ORB_create()),('BRISK',cv2.BRISK_create())]:
        kp,desc=det.detectAndCompute(a,None)
        if desc is None or not len(kp): raise RuntimeError(f'{name}: sin descriptores en fixture')
        descriptors[name]=len(kp)
    x=np.array([[0.,0.],[0.,1.],[1.,0.],[1.,1.]])
    y=[0,0,1,1]
    m=LogisticRegression().fit(x,y)
    assert m.predict_proba(x).shape==(4,2)
    if not args.analytics_only:
        from flask import Flask
        app=Flask(__name__)
        @app.get('/')
        def ok(): return 'ok'
        assert app.test_client().get('/').status_code==200
    assert len(pd.DataFrame(x))==4
    fig,ax=plt.subplots();ax.plot([0,1],[0,1]);fig.canvas.draw();plt.close(fig)
    versions={p:md.version(p) for p in ['numpy','pandas','scikit-learn','matplotlib'] + ([] if args.analytics_only else ['Flask'])}
    versions['cv2']=cv2.__version__
    print(json.dumps({'status':'PASS','purpose':'ANALYTICS_SMOKE_ONLY' if args.analytics_only else 'ENV_SMOKE_ONLY','python':sys.version.split()[0],'versions':versions,'fixture_keypoints':descriptors},indent=2))
if __name__=='__main__': main()

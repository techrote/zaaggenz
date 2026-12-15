"""Local nested pulse/spectral pattern study; never publishes or stores input PCM."""
import json, pathlib, subprocess, sys
import numpy as np
from scipy import fft, signal, ndimage, stats
from numpy.lib.stride_tricks import sliding_window_view
SR=24000; STEP=240; N=2048; F=100; CHUNK=8*SR
FB=np.array([25,80,250,1000,4000,10000])
bins=fft.rfftfreq(N,1/SR)
sel=np.stack([(bins>=a)&(bins<b) for a,b in zip(FB[:-1], FB[1:])],axis=1).astype('f')
def run_pcm(path):
    p=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-i',str(path),'-map','0:a:0','-f','f32le','-c:a','pcm_f32le','-ar',str(SR),'-ac','2','pipe:1'],stdout=subprocess.PIPE)
    E=[]; old=np.zeros((N//2,2),np.float32); chunk=p.stdout.read(CHUNK*8); w=signal.windows.hann(N,sym=False).astype('f')
    while chunk:
        nex=p.stdout.read(CHUNK*8)
        x=np.frombuffer(chunk,dtype='<f4').reshape(-1,2); y=np.frombuffer(nex[:N*4],dtype='<f4').reshape(-1,2)
        cat=np.concatenate([old,x,y,np.zeros((N,2),np.float32)])
        frames=sliding_window_view(cat,N,axis=0)[:len(x):STEP]
        P=abs(fft.rfft(frames*w,axis=-1,workers=3))**2
        E.append(P.mean(axis=1)@sel/(N*np.sum(w*w)/2))
        old=x[-N//2:];chunk=nex
    if p.wait()!=0: raise RuntimeError('detector input decode failed')
    return np.concatenate(E)
def rise(E):
    return np.maximum(np.diff(np.log1p(E*20000),axis=0,prepend=np.log1p(E[:1]*20000)),0)
def ccoef(x,f,h=1):
    t=np.arange(len(x))/100
    return np.exp(-2j*np.pi*t*f*h)@x
def strength(x,f,h=1):
    return abs(ccoef(x,f,h))/max(x.sum(),1e-12)
def pick_freq(x,ar):
    t=np.arange(len(x),dtype='f')/100
    w=signal.windows.hann(len(x),sym=False)
    return float(ar[np.argmax(abs(np.exp(-2j*np.pi*ar[:,None]*t)@(x*w)))])
def events(x):
    pk,_=signal.find_peaks(x,distance=6,prominence=max(.02,.32*np.percentile(x,90)))
    return pk
def grid_hit(times, phase, f, k, tol=.026):
    cyc=(times-phase)*f*k
    return float(np.mean(abs(cyc-np.rint(cyc))/(f*k)<=tol)) if len(cyc) else np.nan
def score_scene(data):
    W=rise(data); L=W[:,0]+.45*W[:,1]; U=W[:,3]+W[:,4]
    exact=[1.,2.,4.,8.,12.]
    freqs=np.arange(.75,5.005,.005)
    # Coarse modulation spectrum very narrowly identifies recurring envelope frequencies; not a tempo tracker.
    ps=abs(fft.rfft((L-L.mean())*signal.windows.hann(len(L)),n=fft.next_fast_len(len(L)*2)))**2
    fs=fft.rfftfreq((len(ps)-1)*2,1/100) if (len(ps)-1)*2==fft.next_fast_len(len(L)*2) else fft.rfftfreq(fft.next_fast_len(len(L)*2),1/100)
    peaks=signal.find_peaks(ps)[0]
    ls=sorted([i for i in peaks if .6 <= fs[i] <=13],key=lambda i:ps[i],reverse=True)[:12]
    def summarize(v):return [float(a) for a in np.percentile(v,[25,50,75])] if len(v) else []
    res=[]; rng=np.random.default_rng(842)
    for lo in range(0,len(L)-1599,1600):
        l=L[lo:lo+1600]; u=U[lo:lo+1600]; E=data[lo:lo+1600]
        ll=l[:800]; tt=l[800:]; uu=u[800:]
        chosen=pick_freq(ll,np.linspace(.93,1.07,57))
        phi=-np.angle(ccoef(ll,1.0))/(2*np.pi)
        # Broadband upper events from the TEST half only; hold calibration and candidate grids fixed.
        pk=events(uu); t=(pk+800)/100; lp=events(tt)
        if len(pk)<6 or len(lp)<3:continue
        hh=(1,2,4,8,12)
        obs=np.array([grid_hit(t,phi,1,k) for k in hh]); shift=rng.uniform(.0,1,99)
        null=np.array([[grid_hit(t,phi+s,1,k) for k in hh] for s in shift])
        # Independent slow anchor persistence: circular low-rise vector on held-out half.
        low_align=float(np.real(ccoef(tt,1.)/max(tt.sum(),1e-9)*np.exp(2j*np.pi*phi)))
        fast_lag=float(np.angle(ccoef(uu,4.)*np.conj(ccoef(tt,4.)))/(-2*np.pi*4)*1000)
        # Fold test flux into 24 phase bins at the slow anchor. L/R spectral power remains unreconstructed.
        ph=np.floor((((np.arange(800)/100+8)-phi)%1)*24).astype(int)
        fold=np.stack([np.bincount(ph,weights=W[lo+800:lo+1600,i],minlength=24) for i in range(5)])
        fold=fold/np.maximum(fold.sum(axis=1,keepdims=True),1e-8)
        res.append(dict(start_s=lo/100,fitted_anchor_bpm=chosen*60,anchor_phase=phi,low_anchor_test_in_phase=low_align,
                        low_h=[strength(tt,h) for h in exact],upper_h=[strength(uu,h) for h in exact],
                        hit=obs.tolist(),null_mean=null.mean(0).tolist(),delta=(obs-null.mean(0)).tolist(),
                        fast_upper_minus_low_ms=fast_lag,upper_density=len(pk)/8,fold=fold.tolist(),
                        band_fraction=(E.mean(0)/max(E.mean(0).sum(),1e-8)).tolist()))
    assert res, 'no eligible windows'
    dens=np.array([r['upper_density'] for r in res]); stable=np.array([r['low_anchor_test_in_phase'] for r in res])
    ex=[r for r in res if r['low_anchor_test_in_phase']>.10]; use=ex or res
    phase_sum=np.mean([r['fold'] for r in use],axis=0)
    return {'duration_10ms_s':len(L)/100,'independent_windows':len(res),
      'strongly_stationary_window_count':len(ex),'candidate_anchor_bpm_iqr':summarize([r['fitted_anchor_bpm'] for r in res]),
      'modulation_peaks_hz':[float(fs[i]) for i in ls],
      'grid_hit_pct_each_60_120_240_480_720':(np.mean([r['hit'] for r in res],axis=0)*100).tolist(),
      'phase_scrambled_pct_each':(np.mean([r['null_mean'] for r in res],axis=0)*100).tolist(),
      'stable_window_grid_excess_pct_each':(np.mean([r['delta'] for r in use],axis=0)*100).tolist(),
      'heldout_low_anchor_iqr':summarize(stable),'upper_onsets_per_s_iqr':summarize(dens),
      'anchor_mean_low_high_density_quartiles':[float(np.mean(stable[dens<=np.percentile(dens,25)])),float(np.mean(stable[dens>=np.percentile(dens,75)]))],
      'density_anchor_spearman':float(stats.spearmanr(dens,stable).statistic),
      'low_upper_period_harmonic_vectors_pct':[ (100*np.mean([r[k] for r in use],axis=0)).tolist() for k in ('low_h','upper_h')],
      'spectral_bands_hz':FB.tolist(),'slow_phase_fold_band_peaks_bins':np.argmax(phase_sum,axis=1).tolist(),
      'slow_phase_fold_band_percent':(phase_sum*100).tolist(),'windows':res}
def main():
    name,out=sys.argv[1:3]
    pathlib.Path(out).write_text(json.dumps(score_scene(run_pcm(name)),indent=2,allow_nan=False),encoding='utf-8')
if __name__=='__main__':main()

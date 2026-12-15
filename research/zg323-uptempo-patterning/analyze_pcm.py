import os, sys, json, subprocess, pathlib, csv, hashlib, re, platform
from datetime import datetime, timezone
import numpy as np
import scipy
from scipy import signal, fft, stats, ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.ticker import FuncFormatter
from numpy.lib.stride_tricks import sliding_window_view

src = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
rate=48000; n=4096; hop=480; chunk=5*rate
N=rate//hop
win=signal.windows.hann(n, sym=False).astype(np.float32)
freq=fft.rfftfreq(n,1/rate)
gain=np.ones(len(freq));gain[1:-1]=2
gain=(gain/(n*np.sum(win.astype(float)**2))).astype(np.float32)
f2=freq**2
a=(12194**2*f2**2)/((f2+20.6**2)*np.sqrt((f2+107.7**2)*(f2+737.9**2))*(f2+12194**2))
a=a*10**(2/20)
bounds=np.array([25,40,60,80,120,180,250,350,500,710,1000,1410,2000,2830,4000,5660,8000,11300,16000,20000,24001])
bandcuts=np.array([25,80,250,2000,12000])
bands=np.stack([(freq>=lo)&(freq<hi) for lo,hi in zip(bandcuts[:-1], bandcuts[1:])],axis=1).astype('f')
atlas=np.stack([(freq>=lo)&(freq<hi) for lo,hi in zip(bounds[:-1], bounds[1:])],axis=1).astype('f')
p=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-i',str(src),'-map','0:a:0','-f','f32le','-c:a','pcm_f32le','-ar','48000','-ac','2','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
raw=[]; ps=[]; ats=[]; flux=[]; tails=[]; prev=None; seconds=[]; blockn=0; nclips=0; peakglobal=0; eng=0; cross=0; le=0; re_=0
def db(z): return 10*np.log10(np.maximum(z,1e-20))
def peakdb(z): return db(np.asarray(z)**2)
def rough(po):
    take=(freq>=82)&(freq<=7000)
    fq=freq[take]; v=po[take]; pk=signal.find_peaks(v)[0]
    if len(pk)<2 or v.max()<1e-12: return np.nan
    pk=pk[v[pk] >= v.max()*1e-3]
    if len(pk)<2: return np.nan
    pk=pk[np.argsort(v[pk])[-24:]]; f=fq[pk]; amp=np.sqrt(v[pk])
    ii,jj=np.triu_indices(len(f),1)
    sep=np.abs(f[ii]-f[jj])*.24/(.0207*np.minimum(f[ii],f[jj])+18.96)
    w=amp[ii]*amp[jj]
    return float(np.sum(w*(np.exp(-3.5*sep)-np.exp(-5.75*sep)))/np.sum(w))
def get_rows(start,bo,po):
    for k in range(len(bo)//rate):
        x=bo[k*rate:(k+1)*rate]
        y=po[k*N:(k+1)*N]; pm=y.mean(0)
        r=x.astype(np.float64)
        power=np.mean(r*r); peak=np.max(np.abs(x))
        s=[rough(y[i]) for i in (10,30,50,70,90)]; s=[v for v in s if np.isfinite(v)]
        ff=(freq>=100)&(freq<=10000); flat=np.exp(np.log(pm[ff]+1e-18).mean())/(pm[ff]+1e-18).mean()
        ce=float(np.sum(freq[ff]*pm[ff])/max(pm[ff].sum(),1e-20))
        lm=(freq>=35)&(freq<=145); low=float(freq[lm][np.argmax(pm[lm])])
        seconds.append([start+k,float(db(power)),float(peakdb(peak)),float(db(np.sum(pm*a*a))),float(flat),ce,(float(np.median(s)) if s else np.nan),low,*(pm@bands),*(pm@atlas)])
buf=p.stdout.read(chunk*8)
while buf:
    following=p.stdout.read(chunk*8)
    x=np.frombuffer(buf,dtype='<f4').reshape(-1,2)
    future=np.frombuffer(following[:n*8],dtype='<f4').reshape(-1,2)
    pad=np.concatenate([x,future,np.zeros((n,2),np.float32)])
    fulln=(len(x)//rate)*rate
    blockn+=len(x)
    xx=x.astype(float)
    eng+=np.sum(xx**2); cross+=xx[:,0]@xx[:,1]; le+=xx[:,0]@xx[:,0];re_+=xx[:,1]@xx[:,1]
    peakglobal=max(peakglobal,float(np.max(np.abs(x))));nclips+=int(np.count_nonzero(np.abs(x)>1))
    if fulln:
        windows=sliding_window_view(pad,n,axis=0)[0:fulln:hop]
        z=fft.rfft(windows*win,axis=-1,workers=3)
        po=((z.real*z.real+z.imag*z.imag).mean(axis=1)*gain)
        get_rows(int((blockn-len(x))/rate),x[:fulln],po)
        bp=po@bands
        fl=np.log1p(bp*5000)
        old=fl[0] if prev is None else prev
        flux.append(np.maximum(np.diff(fl,axis=0,prepend=old[None]),0))
        prev=fl[-1]
        tails.append(bp)
    buf=following
err=p.stderr.read(); assert p.wait()==0,err
arr=np.asarray(seconds,float); e=np.concatenate(tails); novel=np.concatenate(flux)
assert len(arr)>=60 and 0 <= blockn/rate-len(arr) < 1, (blockn/rate,len(arr))
assert np.isfinite(arr[:,:6]).all()
def corr_curve(seq,lo=18,hi=420):
    one=seq-ndimage.uniform_filter1d(seq,size=201)
    cc=signal.correlate(one,one,method='fft')[len(one)-1:len(one)+hi]
    return cc[lo:]/max(cc[0],1e-10)
def pulses(seq,lo=18,hi=420):
    c=corr_curve(seq,lo,hi)
    peaks=signal.find_peaks(c)[0]
    best=sorted(peaks,key=lambda i:c[i],reverse=True)[:8]
    return [[int((i+lo)*10),round(float(6000/(i+lo)),2),round(float(c[i]),4)] for i in best]
# 100 Hz onset envelope. 60 s non-overlapping tempo candidates, no forced global tempo.
centers=[]; plist=[]
for i in range(0,len(novel)-5999,6000):
    a0=novel[i:i+6000,0]+.5*novel[i:i+6000,1]
    dd=pulses(a0,24,43)
    if dd: centers.append(i/100+30); plist.append(dd[0])
# BS.1770-family/EBU R128 metering via FFmpeg for the same complete input.
meter=subprocess.run(['ffmpeg','-hide_banner','-nostdin','-i',str(src),'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,encoding='utf-8',errors='replace')
assert meter.returncode==0
eb=meter.stderr.rsplit('Summary:',1)[-1].strip()
# Preserve only metering summary, not input metadata or audio.
(out/'EBU-R128.txt').write_text(eb+'\n',encoding='utf-8')
good=(arr[:,1]>-35)&np.isfinite(arr[:,6]); weights=arr[:,8:12]
def qs(x): return {str(k):round(float(np.nanpercentile(x,k)),5) for k in [5,10,25,50,75,90,95]}
def block_corr(x,y,good,span=30,B=399):
    batches=[np.arange(i,min(i+span,len(x))) for i in range(0,len(x),span)]
    rng=np.random.default_rng(14301)
    def rho(a0): 
        a0=a0[good[a0]]
        return stats.spearmanr(x[a0],y[a0]).statistic
    point=rho(np.arange(len(x)))
    bs=[rho(np.concatenate([batches[i] for i in rng.integers(0,len(batches),len(batches))])) for _ in range(B)]
    return [round(float(point),4),*[round(float(np.percentile(bs,k)),4) for k in (2.5,97.5)]]
rows=[['raw RMS vs roughness',arr[:,1],arr[:,6]],['A-weighted level vs roughness',arr[:,3],arr[:,6]],
      ['flatness vs roughness',arr[:,4],arr[:,6]],['bass share vs roughness',weights[:,0]/np.maximum(weights.sum(1),1e-12),arr[:,6]]]
def time_mm(s):return f"{int(s)//60}:{int(s)%60:02d}"
idx=np.argsort(np.where(good,arr[:,6],np.nan_to_num(-np.inf)))[-30:]
# highest blocks by mean roughness on contiguous 10 s, >=8 eligible seconds.
block25=[]
for i in range(0,len(arr)-9,10):
    v=good[i:i+10]
    if v.sum()>=8:
        block25.append([i,float(np.mean(arr[i:i+10,6][v])),float(np.mean(arr[i:i+10,1][v]))])
rank=sorted(block25,key=lambda p:p[1],reverse=True)
robust_tempo=[z[1] for z in plist if z[2]>=.10]
monoCorr=cross/(le*re_)**.5
meta={'source_bytes':src.stat().st_size,'source_sha256':hashlib.file_digest(src.open('rb'),'sha256').hexdigest(),
      'input_track':src.stem,'pcm_frames':blockn,'pcm_rate_hz':rate,'channels':2,
      'pcm_dtype':'float32 little-endian (stream; not stored)','duration_s':blockn/rate,'complete_seconds':len(arr),
      'whole_mix_rms_dbfs':float(db(eng/(2*blockn))),'sample_peak_dbfs':float(peakdb(peakglobal)),
      'decoded_values_above_full_scale':nclips,'channel_corr':monoCorr,'ebur128':eb,
      'second_quantiles':{k:qs(arr[:,i]) for i,k in enumerate(['time','rms_dbfs','sample_peak_dbfs','a_weighted_dbfs','flatness','centroid_hz','roughness_index','low_peak_hz']) if i},
      'band_power_fractions_25_to_12k':(weights.sum(0)/weights.sum()).tolist(),
      'band_limits_hz':bandcuts.tolist(),'tempo_bass_onset_full_mix_candidates_lag_ms_bpm_strength':pulses(novel[:,0]+.5*novel[:,1]),
      'tempo_high_onset_full_mix_candidates_lag_ms_bpm_strength':pulses(novel[:,3]),
      'tempo_local_windows_high_confidence_count':len(robust_tempo),'tempo_local_windows_with_candidates':len(plist),
      'tempo_local_minutes_all':[[x,y] for x,y in zip(centers,plist)],
      'tempo_local_high_confidence_bpm_quantiles':qs(robust_tempo) if len(robust_tempo) else {},
      'correlation_active_count':int(good.sum()),'corr_spearman_point_30s_block_bootstrap_95pct':{nm:block_corr(x,y,good) for nm,x,y in rows},
      'high_roughness_10s_starts':rank[:8],'low_roughness_10s_starts':rank[-8:][::-1],
      'software':{'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'matplotlib':matplotlib.__version__},
      'limits':'No listening, calibrated SPL, proprietary loudness, ISO roughness, BPM annotation, isolation, causality or taste inference. STFT power averages L/R; right padding only at EOF.'}
(out/'ANJ-PCM-summary.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
with (out/'ANJ-PCM-per-second.csv').open('w',newline='',encoding='utf-8') as f:
    wr=csv.writer(f);wr.writerow(['start_s','rms_dbfs','sample_peak_dbfs','a_weighted_dbfs','spectral_flatness_100_10000','centroid_hz_100_10000','roughness_proxy','low_strongest_bin_35_145_hz','power_25_80','power_80_250','power_250_2000','power_2000_12000']+[f'power_{lo}_{hi}' for lo,hi in zip(bounds[:-1],bounds[1:])]);wr.writerows(arr)
t=arr[:,0]/60
def sm(z,k=10):return ndimage.uniform_filter1d(z,size=k,axis=0,mode='nearest')
plt.style.use('seaborn-v0_8-whitegrid')
with PdfPages(out/'ANJ-PCM-analysis.pdf',metadata={'Title':'AN-J mix: PCM signal analysis','Author':'Dot','Subject':'Derived metrics only; no source audio'}) as pdf:
    fig,ax=plt.subplots(4,1,figsize=(12,13),sharex=True,layout='constrained');fig.suptitle('48 kHz stereo PCM | full-duration analysis',fontsize=18)
    ax[0].plot(t,arr[:,2],c='#8ba9c4',lw=.55,label='1 s sample peak');ax[0].plot(t,db(sm(10**(arr[:,1]/10))),c='#18395a',lw=1.1,label='10 s power-averaged RMS')
    ax[0].axhline(0,c='#a74239',ls='--',lw=.75);ax[0].set_ylabel('dBFS');ax[0].legend(loc='lower left');ax[0].set_ylim(max(-80,np.nanmin(arr[:,1])-2),max(5,np.max(arr[:,2])+1))
    im=ax[1].pcolormesh(np.arange(len(t)+1)/60,bounds,db(sm(arr[:,12:] )).T,cmap='magma',vmin=-64,vmax=-10,shading='flat');ax[1].set_yscale('log');ax[1].set_ylim(25,20000);ax[1].set_ylabel('Band edge · Hz');fig.colorbar(im,ax=ax[1],label='10 s avg band power · dBFS')
    sh=sm(weights);ax[2].stackplot(t,(sh/np.maximum(sh.sum(axis=1)[:,None],1e-15)).T,labels=['25–80 Hz','80–250 Hz','250 Hz–2 kHz','2–12 kHz'],colors=['#3d3277','#666bb3','#d17a55','#e5b658'],alpha=.9);ax[2].legend(loc='lower left',ncol=4);ax[2].set_ylim(0,1);ax[2].set_ylabel('Share of 25 Hz–12 kHz')
    ax[3].plot(t,arr[:,6],c='#8a5f93',lw=.6,alpha=.65,label='1 s roughness proxy');ax[3].plot(t,sm(np.where(np.isfinite(arr[:,6]),arr[:,6],np.nanmedian(arr[:,6]))),c='#4b2061',lw=1.2,label='10 s average');ax[3].set_ylabel('Unitless proxy');ax[3].legend(loc='upper left');ax[3].set_xlabel('Minutes into mix');ax[3].set_xlim(0,len(t)/60)
    pdf.savefig(fig);fig.savefig(out/'ANJ-PCM-overview.png',dpi=155);plt.close(fig)
    fig,ax=plt.subplots(3,1,figsize=(12,10),layout='constrained');fig.suptitle('Periodicity, amplitude distribution and proxy check',fontsize=17)
    ls=np.arange(18,421)*10
    ax[0].plot(ls,corr_curve(novel[:,0]+.5*novel[:,1]),label='low-band onset envelope')
    ax[0].plot(ls,corr_curve(novel[:,3]),label='2–12 kHz onset envelope')
    ax[0].axhline(0,c='black',lw=.5);ax[0].set_xlabel('Lag · ms');ax[0].set_ylabel('Normalized autocorrelation');ax[0].legend()
    ax[1].scatter(np.asarray(centers)/60,[v[1] for v in plist],c=[v[2] for v in plist],s=26,cmap='viridis')
    ax[1].set_ylabel('Fast pulse candidate · BPM');ax[1].set_xlabel('Minute');ax[1].set_title('Per non-overlapping minute; best local peak in 140–250 BPM, darker = weaker')
    ax[2].scatter(arr[good,3],arr[good,6],c=arr[good,4],s=8,cmap='plasma',alpha=.35);ax[2].set_xlabel('A-weighted 1 s level · dBFS');ax[2].set_ylabel('Roughness proxy');ax[2].set_title('Confounds: frequency weighting and flatness are not listener preference')
    pdf.savefig(fig);plt.close(fig)
    if rank:
        fig,ax=plt.subplots(2,1,figsize=(12,8),layout='constrained');fig.suptitle('Event-scale contrast: highest vs lowest 10 s roughness proxy (not a taste ranking)')
        for panel,q in zip(ax,(rank[0],rank[-1])):
            k=int(q[0]); part=e[k*100:(k+10)*100]; ts=np.arange(len(part))/100
            for i,(lo,hi) in enumerate(zip(bandcuts[:-1],bandcuts[1:])):
                panel.plot(ts,db(part[:,i]),lw=.8,label=f'{lo}–{hi} Hz')
            panel.set_title(f'{time_mm(k)} to {time_mm(k+10)} | mean proxy {q[1]:.4f} | avg sec RMS {q[2]:.1f} dBFS');panel.set_ylim(-90,0);panel.set_ylabel('Frame band power · dBFS');panel.set_xlabel('Seconds into excerpt');panel.legend(ncol=4,loc='lower right')
        pdf.savefig(fig);plt.close(fig)
print(json.dumps(meta))

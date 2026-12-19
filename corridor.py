"""Run after ComfyUI has started in Colab."""
from pathlib import Path
import requests, subprocess, time

base = 'http://127.0.0.1:8188'
root = Path('/content/ComfyUI')
prompt = """10 second continuous first person psychological horror shot, photorealistic Japanese haunted hospital at midnight. Cold cyan fluorescent lighting, wet tiled floor, red emergency lamp, slow handheld push forward. 0-4 seconds empty dark hallway, humming electricity and distant bare footsteps. At 4 seconds light flickers off once. At 5 seconds a pale adult female apparition in a long dirty white dress stands motionless ten meters ahead, wet black hair obscuring her face. At 7 seconds all sound stops, she tilts her head sideways. At 8 seconds she suddenly hurtles straight into the lens, hair flying, filling the entire frame with black sunken eyes and a screaming open mouth, a sharp string shriek and deep impact. Hold the terrifying close-up until blackout at 9.7 seconds. No gore, no subtitles, no music."""
graph = {}
def node(i, kind, **args):
    graph[str(i)] = dict(class_type=kind, inputs=args)
    return [str(i), 0]

def render():
    info = requests.get(base+'/object_info', timeout=60).json()
    weights = next((root/'models/diffusion_models').glob('minimax_h3_fl2va_pruned_*.safetensors'))
    model = node(1,'UNETLoader',unet_name=weights.name,weight_dtype='default')
    model = node(2,'LoraLoaderModelOnly',model=model,lora_name='minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors',strength_model=1.)
    clip = node(3,'CLIPLoader',clip_name='qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors',type='minimax',device='default')
    vae = node(4,'VAELoader',vae_name='minimax_h3_video_vae_fp16.safetensors')
    audio = node(5,'VAELoader',vae_name='minimax_h3_audio_vae_fp32.safetensors')
    cond = node(6,'MiniMaxH3ImageToVideo',clip=clip,vae=vae,prompt=prompt,width=608,height=352,length=243)
    guider = node(7,'BasicGuider',model=model,conditioning=cond)
    sigmas = node(8,'BasicScheduler',model=model,scheduler='simple',steps=8,denoise=1.)
    sampler = node(9,'KSamplerSelect',sampler_name='res_multistep')
    noise = node(10,'RandomNoise',noise_seed=173904)
    samples = node(11,'SamplerCustomAdvanced',noise=noise,guider=guider,sampler=sampler,sigmas=sigmas,latent_image=['6',1])
    frames = node(12,'VAEDecode',samples=samples,vae=vae)
    sound = node(13,'VAEDecodeAudio',samples=samples,vae=audio)
    movie = node(14,'CreateVideo',images=frames,audio=sound,fps=24.)
    node(15,'SaveVideo',video=movie,filename_prefix='video/Corridor',format='auto',codec='auto')
    for n in graph.values():
        for k,v in info[n['class_type']]['input']['required'].items():
            if k not in n['inputs']:
                n['inputs'][k] = v[1]['default']
    ticket = Path('/content/corridor_job.txt')
    if not ticket.exists():
        r = requests.post(base+'/prompt',json={'prompt':graph},timeout=90)
        if not r.ok:
            raise RuntimeError(r.text[:2000])
        ticket.write_text(r.json()['prompt_id'])
    job = ticket.read_text()
    print('ComfyUI',job,flush=True)
    for _ in range(720):
        h = requests.get(base+'/history/'+job,timeout=20).json().get(job)
        if h:
            if h['status']['status_str']=='error':
                raise RuntimeError(str(h['status']['messages'])[:1200])
            files = [f for group in h['outputs']['15'].values() if isinstance(group,list) for f in group if isinstance(f,dict) and 'filename' in f]
            src = root/'output'/files[0]['subfolder']/files[0]['filename']
            break
        time.sleep(5)
    else:
        raise TimeoutError(job)
    out = '/content/Corridor.mp4'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(src),'-t','10','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',out],check=True)
    return out

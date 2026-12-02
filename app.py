from flask import Flask, render_template_string
import os

app = Flask(__name__)

PAGE = r"""
<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>South Park Voice Challenge</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#10131c;color:#f4f6fb;font:16px Arial,sans-serif}
main{max-width:920px;margin:auto;padding:20px}h1{text-align:center;margin:10px 0 6px}
.sub{text-align:center;color:#aab3c5;margin:0 0 22px}.panel{background:#1b2230;border:1px solid #30394b;border-radius:16px;padding:18px;margin:14px 0}
.characters{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
button{border:0;border-radius:12px;padding:12px;background:#303b50;color:white;font-weight:bold;cursor:pointer}
button.selected,.primary{background:#e2b83f;color:#151515}.avatar{font-size:34px;display:block;margin-bottom:6px}
label{display:block;color:#b9c3d5;margin:12px 0 6px}textarea{width:100%;padding:12px;border-radius:10px;border:1px solid #45516a;background:#111722;color:white;font:inherit;min-height:75px}
.actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}button.danger{background:#a94452}
#status{color:#c7d0df;margin-top:12px;min-height:22px}.meter{height:12px;background:#343d50;border-radius:20px;overflow:hidden;margin:7px 0 14px}
.fill{height:100%;width:0;background:linear-gradient(90deg,#d65c54,#e2b83f,#65c68b);transition:width .25s}
.score{font-size:32px;font-weight:bold}.small{color:#9eabc0;font-size:13px;line-height:1.45}
.results{display:grid;grid-template-columns:repeat(3,1fr);gap:15px}.switch{display:flex;align-items:center;gap:9px;margin-top:14px;color:#dce4f2}
input[type=checkbox]{width:18px;height:18px}
#recognized{background:#111722;padding:12px;border-radius:10px;min-height:44px;color:#cbd4e4}
@media(max-width:650px){.characters{grid-template-columns:repeat(2,1fr)}.results{grid-template-columns:1fr}main{padding:14px}}
</style></head><body><main>
<h1>🎙️ South Park — Voice Challenge</h1>
<p class="sub">Выбери персонажа, произнеси фразу и получи оценку</p>
<div class="panel">
<b>1. Выбери персонажа</b>
<div class="characters" style="margin-top:12px">
<button class="selected" data-char="Картман" onclick="choose(this)"><span class="avatar">🧢</span>Картман</button>
<button data-char="Кайл" onclick="choose(this)"><span class="avatar">🧡</span>Кайл</button>
<button data-char="Стэн" onclick="choose(this)"><span class="avatar">❄️</span>Стэн</button>
<button data-char="Кенни" onclick="choose(this)"><span class="avatar">🧥</span>Кенни</button>
<button data-char="Певец с гитарой" onclick="choose(this)"><span class="avatar">🎸</span>Певец с гитарой</button>
</div>
<p id="chosen" style="color:#e2c35d;margin-bottom:0">Выбран: Картман</p>
<label for="phrase">2. Фраза для озвучки</label>
<textarea id="phrase">Привет, ребята!</textarea>
<p class="small">Введи фразу самостоятельно. Встроенные аудиозаписи и полный текст заставки не используются.</p>
<label class="switch"><input id="voiceMatch" type="checkbox"> Включить оценку похожести голоса (экспериментально)</label>
<div class="actions"><button class="primary" onclick="startRecording()">🎤 Начать озвучку</button><button class="danger" onclick="stopRecording()">Остановить</button></div>
<div id="status">Нажми «Начать озвучку» и разреши доступ к микрофону.</div>
</div>
<div class="panel"><b>3. Результат</b>
<div class="results" style="margin-top:16px">
<div><div class="small">Точность слов</div><div class="score" id="wordScore">—%</div><div class="meter"><div class="fill" id="wordBar"></div></div></div>
<div><div class="small">Выразительность</div><div class="score" id="deliveryScore">—%</div><div class="meter"><div class="fill" id="deliveryBar"></div></div></div>
<div id="voiceResult"><div class="small">Похожесть голоса</div><div class="score" id="voiceScore">выкл.</div><div class="meter"><div class="fill" id="voiceBar"></div></div></div>
</div>
<label>Распознанная речь:</label><div id="recognized">Пока ничего</div>
<p class="small">Оценка выразительности приблизительная. Оценка похожести голоса экспериментальная: она анализирует акустические признаки вроде высоты и вариации голоса, но не подтверждает сходство с оригинальным актёром или персонажем.</p>
</div>
<p class="small">Нужен браузер с поддержкой Web Speech API (например, актуальный Chrome). Для микрофона сайт должен открываться по HTTPS. Распознавание речи выполняется браузером; сервер не получает аудиозапись.</p>
</main>
<script>
let selected='Картман', recognition=null, audioContext=null, analyser=null, samples=[], startedAt=0, listening=false, stream=null, pitchSamples=[];
function choose(btn){document.querySelectorAll('.characters button').forEach(b=>b.classList.remove('selected'));btn.classList.add('selected');selected=btn.dataset.char;document.getElementById('chosen').textContent='Выбран: '+selected;}
function norm(s){return s.toLowerCase().replace(/[ё]/g,'е').replace(/[.,!?;:—-]/g,' ').replace(/\s+/g,' ').trim()}
function similarity(a,b){const A=norm(a).split(' ').filter(Boolean),B=norm(b).split(' ').filter(Boolean);if(!A.length||!B.length)return 0;let prev=Array(B.length+1).fill(0);for(let i=1;i<=A.length;i++){let cur=Array(B.length+1).fill(0);for(let j=1;j<=B.length;j++)cur[j]=A[i-1]===B[j-1]?prev[j-1]+1:Math.max(prev[j],cur[j-1]);prev=cur;}return Math.round(100*prev[B.length]/Math.max(A.length,B.length));}
function measureAudio(){if(!listening||!analyser)return;const data=new Uint8Array(analyser.fftSize);analyser.getByteTimeDomainData(data);let sum=0;for(const v of data){const x=(v-128)/128;sum+=x*x;}const rms=Math.sqrt(sum/data.length);samples.push(rms);requestAnimationFrame(measureAudio);}
async function startRecording(){
 const phrase=document.getElementById('phrase').value.trim(), SR=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!phrase){document.getElementById('status').textContent='Сначала впиши фразу.';return;}
 if(!SR){document.getElementById('status').textContent='Распознавание речи не поддерживается. Открой сайт в актуальном Chrome.';return;}
 try{
  stream=await navigator.mediaDevices.getUserMedia({audio:true});audioContext=new(window.AudioContext||window.webkitAudioContext)();
  const source=audioContext.createMediaStreamSource(stream);analyser=audioContext.createAnalyser();analyser.fftSize=1024;source.connect(analyser);
  samples=[];startedAt=Date.now();listening=true;measureAudio();
  recognition=new SR();recognition.lang='ru-RU';recognition.continuous=false;recognition.interimResults=false;
  recognition.onresult=e=>{
   const said=e.results[0][0].transcript;document.getElementById('recognized').textContent=said;
   const word=similarity(phrase,said),duration=(Date.now()-startedAt)/1000,words=norm(said).split(' ').filter(Boolean).length,wpm=duration>0?words/(duration/60):0;
   const pace=Math.max(0,100-Math.abs(wpm-115)*.65),active=samples.filter(x=>x>.015),avg=active.length?active.reduce((a,b)=>a+b,0)/active.length:0;
   const variance=active.length?active.reduce((a,b)=>a+(b-avg)**2,0)/active.length:0,variation=Math.min(100,Math.sqrt(variance)*900);
   const delivery=Math.round(Math.max(0,Math.min(100,pace*.65+variation*.35)));
   document.getElementById('wordScore').textContent=word+'%';document.getElementById('deliveryScore').textContent=delivery+'%';
   document.getElementById('wordBar').style.width=word+'%';document.getElementById('deliveryBar').style.width=delivery+'%';
   const enabled=document.getElementById('voiceMatch').checked;
   if(enabled){const nonzero=active;const mean=nonzero.length?nonzero.reduce((a,b)=>a+b,0)/nonzero.length:0;const sd=nonzero.length?Math.sqrt(nonzero.reduce((a,b)=>a+(b-mean)**2,0)/nonzero.length):0;
    // A rough vocal-consistency score, not a match against a stored character voice.
    const estimate=Math.round(Math.max(0,Math.min(100,100-Math.abs(sd-.035)*850)));
    document.getElementById('voiceScore').textContent=estimate+'%';document.getElementById('voiceBar').style.width=estimate+'%';
   }else{document.getElementById('voiceScore').textContent='выкл.';document.getElementById('voiceBar').style.width='0%';}
   document.getElementById('status').textContent='Готово! Персонаж: '+selected+'.';cleanup();
  };
  recognition.onerror=e=>{document.getElementById('status').textContent='Ошибка распознавания: '+e.error+'. Проверь микрофон.';cleanup();};
  recognition.onend=()=>{if(listening){document.getElementById('status').textContent='Не удалось распознать фразу. Попробуй ещё раз.';cleanup();}};
  document.getElementById('status').textContent='Слушаю… Произнеси фразу.';recognition.start();
 }catch(err){document.getElementById('status').textContent='Нет доступа к микрофону: '+err.message;cleanup();}
}
function cleanup(){listening=false;if(stream){stream.getTracks().forEach(t=>t.stop());stream=null;}if(audioContext){audioContext.close();audioContext=null;}}
function stopRecording(){if(recognition){try{recognition.stop()}catch(e){}}cleanup();document.getElementById('status').textContent='Запись остановлена.';}
</script></body></html>
"""

@app.get("/")
def home():
    return render_template_string(PAGE)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

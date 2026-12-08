/* global AFRAME */
const exercises = [
  { title: '雙手向前抬舉', category: '肩部與上肢活動', instruction: '緩慢向前抬起雙手，至舒適高度後放下。', motion: 'front', duration: 6000 },
  { title: '手肘彎曲伸直', category: '手肘活動與協調', instruction: '雙手慢慢彎曲靠近肩膀，再自然伸直。', motion: 'elbow', duration: 6000 },
  { title: '手掌張開與握拳', category: '手指與手部協調', instruction: '慢慢張開五指，再輕輕握拳。', motion: 'hands', duration: 6000 },
  { title: '伏地挺身', category: '胸部與上肢肌力', instruction: '雙手撐地，緩慢彎曲手肘降低身體，再推回起始位置。依能力練習，不勉強。', motion: 'pushup', duration: 3000 }
];

// Fetch and decode once, then give each presentation its own skeleton/mixer.
let sharedCoachPromise;
const modelState = { percent: 0, ready: 0, error: false };
function reportModelState() {
  window.dispatchEvent(new CustomEvent('coach-load-state'));
}
function loadCoach() {
  if (!sharedCoachPromise) sharedCoachPromise = new Promise((resolve,reject) => {
    new THREE.GLTFLoader().load('assets/stretch-coach.glb', resolve, (event) => {
      if (event.total) modelState.percent = Math.min(95,Math.round(event.loaded/event.total*95));
      reportModelState();
    }, reject);
  });
  return sharedCoachPromise;
}
function cloneCoach(source) {
  const clone = source.clone(true);
  const sourceNodes = [], cloneNodes = [];
  source.traverse((node) => sourceNodes.push(node));
  clone.traverse((node) => cloneNodes.push(node));
  const mapping = new Map(sourceNodes.map((node,index) => [node,cloneNodes[index]]));
  sourceNodes.forEach((node) => {
    if (!node.isSkinnedMesh) return;
    const target = mapping.get(node);
    target.bind(new THREE.Skeleton(node.skeleton.bones.map((bone) => mapping.get(bone)),
      node.skeleton.boneInverses.map((matrix) => matrix.clone())),node.bindMatrix.clone());
  });
  return clone;
}
AFRAME.registerComponent('coach-model', {
  dependencies: ['coach-player'],
  init() {
    loadCoach().then((gltf) => {
      const model=cloneCoach(gltf.scene);
      model.animations=gltf.animations;
      this.el.setObject3D('mesh',model);
      this.el.emit('model-loaded',{format:'gltf',model});
      modelState.ready += 1;
      if(modelState.ready === 2) modelState.percent=100;
      reportModelState();
    }).catch(() => { modelState.error=true; reportModelState(); });
  }
});

function part(parent, primitive, attrs) {
  const el = document.createElement(`a-${primitive}`);
  Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, value));
  parent.appendChild(el);
  return el;
}

AFRAME.registerComponent('coach-player', {
  init() {
    this.clipName = '待機動作';
    this.detail = false;
    this.userZoom = 1.15;
    this.userRotation = 0;
    this.el.addEventListener('model-loaded', (event) => {
      this.clips = event.detail.model.animations;
      this.mixer = new THREE.AnimationMixer(event.detail.model);
      if (this.el.id === 'demoCoach') {
        // Keep presentation projection independent of AR.js camera calibration.
        this.displayScene = new THREE.Scene();
        this.displayScene.add(event.detail.model);
        this.displayModel = event.detail.model;
        this.displayScene.add(new THREE.HemisphereLight(0xffffff,0x71858a,2));
        const key = new THREE.DirectionalLight(0xffffff,2.5);
        key.position.set(-2,4,5);
        this.displayScene.add(key);
        this.displayCamera = new THREE.PerspectiveCamera(35,1,.1,100);
        this.displayCamera.position.set(0,.9,3.3);
        this.displayCamera.lookAt(0,.9,0);
        this.displayRenderer = new THREE.WebGLRenderer({alpha:true,antialias:true});
        this.displayRenderer.setPixelRatio(Math.min(devicePixelRatio || 1,2));
        this.displayRenderer.setClearColor(0x000000,0);
        this.displayRenderer.outputColorSpace=THREE.SRGBColorSpace;
        this.displayRenderer.domElement.className='coach-canvas';
        document.getElementById('cameraStage').appendChild(this.displayRenderer.domElement);
      }
      this.playClip(this.clipName);
    });
  },
  playClip(name) {
    this.clipName = name;
    if (!this.mixer) return;
    const clip = this.clips.find((item) => item.name === name);
    if (!clip) return;
    const previous = this.current;
    const next = this.mixer.clipAction(clip);
    if (previous === next) {
      // Blend through a duplicate action for replay, keeping the current pose.
      this.current = this.mixer.clipAction(clip.clone());
    } else this.current = next;
    this.current.reset().setLoop(THREE.LoopRepeat, Infinity);
    this.current.clampWhenFinished = true;
    this.current.setEffectiveTimeScale(name === '伏地挺身' ? .6 : 1).setEffectiveWeight(1).play();
    if (previous) this.current.crossFadeFrom(previous, .55, false);
  },
  tick(time, delta) {
    if (this.mixer) this.mixer.update(Math.min(delta, 100)/1000);
    if (this.displayRenderer) {
      const stage=document.getElementById('cameraStage').getBoundingClientRect();
      const card=document.getElementById('controlCard');
      const cardTop=card.classList.contains('hidden') ? stage.bottom-16 : card.getBoundingClientRect().top-12;
      const top=Math.min(155,stage.height*.23);
      const bottom=Math.max(top+80,cardTop-stage.top);
      const height=Math.max(1,bottom-top);
      if(this.displayWidth!==stage.width || this.displayHeight!==stage.height) {
        this.displayRenderer.setSize(stage.width,stage.height,false);
        this.displayWidth=stage.width;this.displayHeight=stage.height;
      }
      this.displayCamera.aspect=stage.width/height;
      this.displayCamera.updateProjectionMatrix();
      // Frame the coach in the free area, but extend the frustum over the whole
      // canvas so only the actual UI card covers it, not a renderer viewport edge.
      this.displayCamera.projectionMatrix.elements[5] *= height/stage.height;
      this.displayCamera.projectionMatrix.elements[9] = (top+bottom)/stage.height-1;
      this.displayCamera.projectionMatrixInverse.copy(this.displayCamera.projectionMatrix).invert();
      const distance=Math.max(this.detail?2.45:3.3,(this.detail?1:1.6)/(2*Math.tan(35*Math.PI/360)*this.displayCamera.aspect))/this.userZoom;
      const alpha=1-Math.exp(-delta/300);
      const floorExercise=this.clipName === '伏地挺身';
      const targetY=floorExercise?1.6:this.detail?1.12:.9;
      this.displayCamera.position.lerp(new THREE.Vector3(0,targetY,distance),alpha);
      this.lookHeight = (this.lookHeight ?? .9) + ((floorExercise?.4:targetY)-(this.lookHeight ?? .9))*alpha;
      this.displayCamera.lookAt(0,this.lookHeight,0);
      this.displayModel.rotation.y += (this.userRotation+(floorExercise?.9:0)-this.displayModel.rotation.y)*alpha;
      this.displayRenderer.setViewport(0,0,stage.width,stage.height);
      this.displayRenderer.clear();
      if(this.el.getAttribute('visible')) {
        this.displayRenderer.render(this.displayScene,this.displayCamera);
      }
    }
  }
});

AFRAME.registerComponent('stretch-coach', {
  init() {
    this.motion = 'idle';
    this.startedAt = performance.now();
    const body = part(this.el, 'entity', { position: '0 1.35 0' });
    // Friendly senior coach: soft proportions, silver hair, glasses and layered sportswear.
    part(body, 'cylinder', { radius: '.095', height: '.16', position: '0 .73 0', color: '#d99d78' });
    part(body, 'sphere', { radius: '.30', position: '0 1.00 0', scale: '.92 1.05 .9', color: '#e7aa83' });
    part(body, 'sphere', { radius: '.305', position: '0 1.10 -.02', scale: '1.02 .63 .96', color: '#eef0ed' });
    part(body, 'sphere', { radius: '.13', position: '-.23 1.13 -.04', scale: '1 .8 .75', color: '#eef0ed' });
    part(body, 'sphere', { radius: '.13', position: '.23 1.13 -.04', scale: '1 .8 .75', color: '#eef0ed' });
    part(body, 'sphere', { radius: '.034', position: '-.09 1.03 .265', color: '#263b3a' });
    part(body, 'sphere', { radius: '.034', position: '.09 1.03 .265', color: '#263b3a' });
    part(body, 'torus', { radius: '.095', 'radius-tubular': '.012', position: '-.09 1.03 .282', rotation: '0 0 0', color: '#314e54' });
    part(body, 'torus', { radius: '.095', 'radius-tubular': '.012', position: '.09 1.03 .282', rotation: '0 0 0', color: '#314e54' });
    part(body, 'box', { width: '.08', height: '.015', depth: '.015', position: '0 1.03 .283', color: '#314e54' });
    part(body, 'sphere', { radius: '.027', position: '0 .95 .285', color: '#cf8e69' });
    part(body, 'torus', { radius: '.065', 'radius-tubular': '.012', arc: '180', position: '0 .89 .275', rotation: '0 0 180', color: '#9c4f46' });
    part(body, 'sphere', { radius: '.42', position: '0 .31 0', scale: '1 .93 .62', color: '#df6947' });
    part(body, 'sphere', { radius: '.33', position: '0 .17 .18', scale: '1 .72 .22', color: '#f18760' });
    part(body, 'box', { width: '.68', height: '.055', depth: '.48', position: '0 -.04 0', color: '#f0b33d' });
    part(body, 'cylinder', { radius: '.29', height: '.28', position: '0 -.19 0', color: '#244d59' });
    this.leftArm = part(body, 'entity', { position: '-.38 .57 0' });
    this.rightArm = part(body, 'entity', { position: '.38 .57 0' });
    [['leftArm', this.leftArm, -1], ['rightArm', this.rightArm, 1]].forEach(([, arm, side]) => {
      part(arm, 'sphere', { radius: '.13', position: `${side * .01} -.08 0`, color: '#df6947' });
      part(arm, 'cylinder', { radius: '.105', height: '.27', position: `${side * .01} -.18 0`, color: '#df6947' });
      part(arm, 'cylinder', { radius: '.086', height: '.32', position: `${side * .01} -.47 0`, color: '#e7aa83' });
      part(arm, 'sphere', { radius: '.105', position: `${side * .01} -.66 0`, scale: '.8 1.15 .65', color: '#e7aa83' });
    });
    part(body, 'cylinder', { radius: '.125', height: '.70', position: '-.17 -.66 0', color: '#315d69' });
    part(body, 'cylinder', { radius: '.125', height: '.70', position: '.17 -.66 0', color: '#315d69' });
    part(body, 'sphere', { radius: '.15', position: '-.17 -1.02 .08', scale: '1 0.55 1.35', color: '#f2eee3' });
    part(body, 'sphere', { radius: '.15', position: '.17 -1.02 .08', scale: '1 0.55 1.35', color: '#f2eee3' });
    part(body, 'ring', { 'radius-inner': '.55', 'radius-outer': '.59', position: '0 -1.10 0', rotation: '90 0 0', color: '#f4b942', opacity: '.55' });
  },
  playMotion(name) { this.motion = name; this.startedAt = performance.now(); },
  tick(time) {
    const duration = this.motion === 'up' ? 7000 : 6500;
    const p = ((time - this.startedAt) % duration) / duration;
    const lift = this.motion === 'idle' ? .04 : (1 - Math.cos(p * Math.PI * 2)) / 2;
    let x = 0, z = 0;
    if (this.motion === 'front') x = -82 * lift;
    if (this.motion === 'side') z = 86 * lift;
    if (this.motion === 'up') { x = -150 * lift; z = 9 * lift; }
    this.leftArm.object3D.rotation.set(THREE.MathUtils.degToRad(x), 0, THREE.MathUtils.degToRad(-z));
    this.rightArm.object3D.rotation.set(THREE.MathUtils.degToRad(x), 0, THREE.MathUtils.degToRad(z));
  }
});

window.addEventListener('DOMContentLoaded', () => {
  const $ = (id) => document.getElementById(id);
  const panels = ['scanGuide', 'welcomePanel', 'exercisePanel', 'finishPanel'];
  let level = 0;
  let demo = false;
  let sound = true;
  let scanAccepted = false;
  let cameraReady = false;
  const syncLoading = () => {
    $('modelProgress').value=modelState.percent;
    $('loadingPercent').textContent=`${modelState.percent}%`;
    if(modelState.error) {
      $('loadingTitle').textContent='人物載入失敗';
      $('loadingMessage').textContent='請檢查網路連線後重試。';
      $('retryLoading').classList.remove('hidden');
    } else if(modelState.ready === 2) $('loadingScreen').classList.add('hidden');
  };
  window.addEventListener('coach-load-state',syncLoading);
  $('retryLoading').addEventListener('click',() => location.reload());
  syncLoading();

  window.addEventListener('arjs-video-loaded',() => {
    const video=document.getElementById('arjs-video');
    if (!video) return;
    cameraReady = true;
    $('cameraStage').prepend(video);
    $('cameraStatus').textContent='相機已開啟';
    if(!$('scanGuide').classList.contains('hidden')) $('safetyBadge').textContent='動作放慢，保持自然呼吸';
    const arSystem=document.querySelector('a-scene').systems.arjs;
    const source=arSystem?._arSession?.arSource;
    if(source) {
      source.onResizeElement=() => {
        const rect=$('cameraStage').getBoundingClientRect();
        const ratio=(video.videoWidth || 640)/(video.videoHeight || 480);
        const width=Math.max(rect.width,rect.height*ratio);
        const height=width/ratio;
        Object.assign(video.style,{width:`${width}px`,height:`${height}px`,marginLeft:`${(rect.width-width)/2}px`,marginTop:`${(rect.height-height)/2}px`});
      };
      source.onResizeElement();
    }
  });
  window.addEventListener('camera-error',() => {
    cameraReady=false;
    $('cameraStatus').textContent='相機尚未開啟';
    $('cameraHelp').textContent='請允許相機權限，並使用 Safari 或 Chrome 開啟。也可以先體驗示範模式。';
    $('safetyBadge').textContent='相機未開啟，目前顯示人物示範';
  });

  const show = (id) => {
    panels.forEach((name) => $(name).classList.toggle('hidden', name !== id));
    $('controlCard').classList.toggle('hidden', id === 'scanGuide');
    $('coachGestures').classList.toggle('hidden',id === 'scanGuide');
  };
  const speak = (text) => {
    if (!sound || !('speechSynthesis' in window)) return;
    speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = 'zh-TW'; utterance.rate = .85;
    speechSynthesis.speak(utterance);
  };
  const coaches = () => [$('markerCoach'), $('demoCoach')].filter(Boolean);
  const clipNames = { idle: '待機動作', front: '雙手向前抬舉', elbow: '手肘彎曲伸直', hands: '手掌張開與握拳', pushup: '伏地挺身', celebrate: '完成慶祝' };
  const motion = (name) => coaches().forEach((coach) => {
    if (coach.id === 'demoCoach') {
      coach.components['coach-player'].detail = name === 'hands';
    }
    const clip = clipNames[name];
    if (!clip) return;
    coach.components['coach-player'].playClip(clip);
  });
  const updateProgress = (finished = false) => {
    const value = finished ? 100 : level / exercises.length * 100;
    $('progressBar').style.width = `${value}%`;
    $('progressLabel').textContent = finished ? '活動完成' : level ? `第 ${level} 關，共 ${exercises.length} 關` : '準備開始';
    [...$('stepDots').children].forEach((dot, index) => dot.classList.toggle('active', finished || index < level));
  };
  const loadLevel = () => {
    const item = exercises[level];
    $('levelLabel').textContent = `第 ${level + 1} 關 · ${item.category}`;
    $('exerciseTitle').textContent = item.title;
    $('exerciseCategory').textContent = item.category;
    $('exerciseInstruction').textContent = item.instruction;
    $('durationBadge').textContent = `約 ${Math.round(item.duration / 1000)} 秒`;
    level += 1;
    $('backButton').classList.toggle('hidden', level === 1);
    updateProgress();
    motion(item.motion);
    speak(`${$('levelLabel').textContent}，${item.title}。${item.instruction}`);
  };
  const found = () => {
    // The marker unlocks the activity once. Present the coach under the camera
    // so AR.js markerLost cannot hide it when the user moves the card away.
    $('demoCoach').setAttribute('visible',true);
    motion('idle');
    show('welcomePanel');
    $('safetyBadge').classList.remove('hidden');
    $('progressLabel').textContent = demo ? '示範模式' : '圖卡辨識成功';
    $('safetyBadge').textContent = demo && !cameraReady ? '相機尚未開啟，目前顯示人物示範' : '動作放慢，保持自然呼吸';
    speak('教練已經準備好了。');
  };

  const surface=$('coachGestures');
  const pointers=new Map();
  let pinchDistance=0, pinchZoom=1;
  const player=() => $('demoCoach').components['coach-player'];
  const distance=() => {
    const [a,b]=[...pointers.values()];
    return Math.hypot(a.x-b.x,a.y-b.y);
  };
  surface.addEventListener('pointerdown',(event) => {
    if(event.pointerType==='mouse' && event.button!==0) return;
    surface.setPointerCapture(event.pointerId);
    pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});
    if(pointers.size===2) { pinchDistance=distance(); pinchZoom=player().userZoom; }
  });
  surface.addEventListener('pointermove',(event) => {
    const previous=pointers.get(event.pointerId);
    if(!previous) return;
    pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});
    if(pointers.size===2 && pinchDistance>0) {
      player().userZoom=Math.max(.6,Math.min(2.8,pinchZoom*distance()/pinchDistance));
    } else if(pointers.size===1) player().userRotation+=(event.clientX-previous.x)*.012;
  });
  const release=(event) => { pointers.delete(event.pointerId); if(pointers.size<2) pinchDistance=0; };
  surface.addEventListener('pointerup',release);
  surface.addEventListener('pointercancel',release);
  surface.addEventListener('lostpointercapture',release);
  surface.addEventListener('dblclick',() => { player().userZoom=1.15; player().userRotation=0; });
  surface.addEventListener('wheel',(event) => {
    event.preventDefault();
    player().userZoom=Math.max(.6,Math.min(2.8,player().userZoom*Math.exp(-event.deltaY*.0015)));
  },{passive:false});

  $('arMarker').addEventListener('markerFound', () => {
    if(!demo && !scanAccepted) {
      scanAccepted=true;
      found();
    }
  });
  $('demoMode').addEventListener('click', () => { demo = true; $('demoCoach').setAttribute('visible', true); found(); });
  $('startButton').addEventListener('click', () => { level = 0; show('exercisePanel'); loadLevel(); });
  $('replayButton').addEventListener('click', () => {
    const item = exercises[level - 1]; motion(item.motion); speak(`再示範一次。${item.instruction}`);
  });
  $('backButton').addEventListener('click', () => {
    if (level <= 1) return;
    level -= 2; loadLevel();
  });
  $('completeButton').addEventListener('click', () => {
      if (level < exercises.length) loadLevel();
      else { show('finishPanel'); updateProgress(true); motion('celebrate'); speak('恭喜完成四個動作，做得很好。'); }
  });
  $('restartButton').addEventListener('click', () => { level = 0; show('exercisePanel'); loadLevel(); });
  $('finishBackButton').addEventListener('click', () => { level = 2; show('exercisePanel'); loadLevel(); });
  $('exitButton').addEventListener('click', () => { demo=false; scanAccepted=false; $('cameraStage').classList.remove('demo-mode'); show('scanGuide'); $('demoCoach').setAttribute('visible', false); $('safetyBadge').classList.add('hidden'); level = 0; updateProgress(); });
  $('soundToggle').addEventListener('click', () => {
    sound = !sound; $('soundToggle').textContent = sound ? '🔊' : '🔇';
    $('soundToggle').setAttribute('aria-label', sound ? '關閉語音提示' : '開啟語音提示');
    if (!sound && 'speechSynthesis' in window) speechSynthesis.cancel();
  });
  show('scanGuide'); updateProgress();
});

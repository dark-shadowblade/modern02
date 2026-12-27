// Stylized 3D Aeroplane, Jet Engine, Sunlit Sky & X-Ray Airfoil Wind Tunnel kit (Deep Dive 3D).
import * as THREE from 'three';

const rnd = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

/** Smooth airfoil shape (cambered NACA-style cross-section) */
export function makeAirfoilShape(chord = 3.2, thick = 0.44, camber = 0.14) {
  const shape = new THREE.Shape();
  const N = 40;
  const upper = [], lower = [];
  for (let i = 0; i <= N; i++) {
    const u = i / N; // 0 = leading edge, 1 = trailing edge
    const x = (u - 0.45) * chord;
    // classic NACA thickness distribution
    const yt = thick * 5 * (0.2969 * Math.sqrt(u) - 0.1260 * u - 0.3516 * u * u + 0.2843 * u * u * u - 0.1015 * u * u * u * u);
    const yc = camber * (u < 0.4 ? (2 * 0.4 * u - u * u) / (0.4 * 0.4) : ((1 - 2 * 0.4) + 2 * 0.4 * u - u * u) / ((1 - 0.4) * (1 - 0.4)));
    upper.push([x, yc + yt]);
    lower.push([x, yc - yt]);
  }
  shape.moveTo(upper[0][0], upper[0][1]);
  for (let i = 1; i <= N; i++) shape.lineTo(upper[i][0], upper[i][1]);
  for (let i = N; i >= 0; i--) shape.lineTo(lower[i][0], lower[i][1]);
  shape.closePath();
  return shape;
}

/** Build a sleek 3D passenger jet aeroplane facing +Z with wings along X. */
export function buildPlane() {
  const g = new THREE.Group();

  const bodyMat = new THREE.MeshStandardMaterial({ color: '#DDE6F0', roughness: 0.34, metalness: 0.16 });
  const accentMat = new THREE.MeshStandardMaterial({ color: '#1754BD', roughness: 0.32, metalness: 0.22 });
  const darkMat = new THREE.MeshStandardMaterial({ color: '#1B2432', roughness: 0.42, metalness: 0.55 });
  const silverMat = new THREE.MeshStandardMaterial({ color: '#A8B6C8', roughness: 0.26, metalness: 0.85 });
  const glassMat = new THREE.MeshStandardMaterial({ color: '#122E4D', roughness: 0.08, metalness: 0.9, emissive: '#081829', emissiveIntensity: 0.25 });
  const winGlow = new THREE.MeshStandardMaterial({ color: '#FFE099', emissive: '#FFB833', emissiveIntensity: 0.55, roughness: 0.25 });
  const glowRed = new THREE.MeshBasicMaterial({ color: '#FF3B3B' });
  const glowGreen = new THREE.MeshBasicMaterial({ color: '#39D98A' });

  // Fuselage (cylinder + sculpted nose cone + tapering tail)
  const fuse = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.46, 4.1, 32), bodyMat);
  fuse.rotation.x = Math.PI / 2; fuse.castShadow = true; fuse.receiveShadow = true;
  g.add(fuse);

  // Subtle blue fuselage stripe
  const stripe = new THREE.Mesh(new THREE.CylinderGeometry(0.466, 0.466, 3.9, 32), accentMat);
  stripe.rotation.x = Math.PI / 2; stripe.position.y = -0.04; stripe.scale.set(1.0, 1.0, 0.25);
  stripe.position.set(0, -0.04, 0.0);
  // Make crisp side belt
  const belt = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.11, 3.95), accentMat);
  belt.position.set(0, -0.06, 0.05);
  g.add(belt);

  // Rounded nose
  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.46, 32, 24), bodyMat);
  nose.scale.set(1, 0.94, 1.95); nose.position.set(0, -0.02, 2.02); nose.castShadow = true;
  g.add(nose);

  // Cockpit windshield wrap
  const cockpit = new THREE.Mesh(new THREE.SphereGeometry(0.40, 24, 16), glassMat);
  cockpit.scale.set(0.92, 0.46, 1.15); cockpit.position.set(0, 0.18, 2.18);
  g.add(cockpit);

  // Passenger windows along both sides
  const winGeo = new THREE.BoxGeometry(0.04, 0.09, 0.065);
  for (let i = -7; i <= 7; i++) {
    for (const s of [-1, 1]) {
      const w = new THREE.Mesh(winGeo, winGlow);
      w.position.set(s * 0.455, 0.09, i * 0.21 + 0.1);
      g.add(w);
    }
  }

  // Tapered tail cone
  const tailCone = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.14, 1.95, 28), bodyMat);
  tailCone.rotation.x = Math.PI / 2; tailCone.position.set(0, 0.08, -2.95); tailCone.castShadow = true;
  g.add(tailCone);

  // Swept main wings with cambered airfoil profile!
  const airfoil = makeAirfoilShape(1.55, 0.21, 0.07);
  const wingGeo = new THREE.ExtrudeGeometry(airfoil, { depth: 3.1, bevelEnabled: true, bevelThickness: 0.03, bevelSize: 0.025, bevelSegments: 2 });
  wingGeo.rotateY(Math.PI / 2); // span along X, chord along Z (+Z leading edge)
  for (const s of [-1, 1]) {
    const wg = new THREE.Group();
    const wMesh = new THREE.Mesh(wingGeo, bodyMat);
    wMesh.scale.set(s, 1, 1);
    wMesh.position.set(s * 0.34, -0.14, 0.35);
    wMesh.rotation.y = s * -0.36; // realistic sweepback
    wMesh.rotation.z = s * 0.08;  // gentle upward dihedral
    wMesh.castShadow = true; wMesh.receiveShadow = true;
    wg.add(wMesh);
    // Winglet at tip
    const winglet = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.56, 0.38), accentMat);
    winglet.position.set(s * 3.22, 0.29, -0.92);
    winglet.rotation.z = s * -0.18;
    winglet.rotation.y = s * -0.36;
    wg.add(winglet);
    // Nav light
    const nav = new THREE.Mesh(new THREE.SphereGeometry(0.055, 12, 12), s < 0 ? glowRed : glowGreen);
    nav.position.set(s * 3.30, 0.55, -0.95);
    wg.add(nav);
    g.add(wg);
  }

  // Vertical tail fin
  const finShape = new THREE.Shape();
  finShape.moveTo(0, 0); finShape.lineTo(1.25, 0); finShape.lineTo(0.42, 1.52); finShape.lineTo(-0.22, 1.52); finShape.closePath();
  const finGeo = new THREE.ExtrudeGeometry(finShape, { depth: 0.11, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 2 });
  finGeo.rotateY(Math.PI / 2);
  const fin = new THREE.Mesh(finGeo, accentMat);
  fin.position.set(-0.055, 0.20, -2.55); fin.castShadow = true;
  g.add(fin);

  // Horizontal stabilizers
  const hShape = new THREE.Shape();
  hShape.moveTo(0, 0); hShape.lineTo(0.75, 0); hShape.lineTo(0.18, 1.38); hShape.lineTo(-0.22, 1.38); hShape.closePath();
  const hGeo = new THREE.ExtrudeGeometry(hShape, { depth: 0.06, bevelEnabled: true, bevelThickness: 0.015, bevelSize: 0.015, bevelSegments: 2 });
  hGeo.rotateX(Math.PI / 2);
  for (const s of [-1, 1]) {
    const hs = new THREE.Mesh(hGeo, bodyMat);
    hs.scale.set(s, 1, 1);
    hs.position.set(s * 0.12, 0.16, -2.85);
    hs.rotation.y = Math.PI / 2;
    hs.scale.set(1, s, 1);
    // simpler crisp stabilizer box-sweep
    const stab = new THREE.Mesh(new THREE.BoxGeometry(1.38, 0.07, 0.56), bodyMat);
    stab.position.set(s * 0.72, 0.16, -3.12);
    stab.rotation.y = s * -0.38;
    stab.rotation.z = s * 0.05;
    stab.castShadow = true;
    g.add(stab);
  }

  // Twin Turbofan Jet Engines with spinning fan blades + animated exhaust plumes!
  const fans = [], plumes = [];
  const exhaustMat = new THREE.MeshBasicMaterial({ color: '#FF7B00', transparent: true, opacity: 0.72, blending: THREE.AdditiveBlending, depthWrite: false });
  const exhaustCoreMat = new THREE.MeshBasicMaterial({ color: '#38D6FF', transparent: true, opacity: 0.82, blending: THREE.AdditiveBlending, depthWrite: false });
  for (const s of [-1, 1]) {
    const eng = new THREE.Group();
    eng.position.set(s * 1.48, -0.44, 0.25);

    // Pylon connecting engine to wing
    const pylon = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.42, 0.72), silverMat);
    pylon.position.set(0, 0.30, -0.05);
    eng.add(pylon);

    // Outer nacelle cowling
    const cowl = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.29, 1.26, 28, 1, true), bodyMat);
    cowl.rotation.x = Math.PI / 2; cowl.castShadow = true;
    eng.add(cowl);
    const cowlIn = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.25, 1.22, 24, 1, true), darkMat);
    cowlIn.material.side = THREE.BackSide; cowlIn.rotation.x = Math.PI / 2;
    eng.add(cowlIn);

    // Shiny intake lip ring
    const lip = new THREE.Mesh(new THREE.TorusGeometry(0.30, 0.042, 14, 32), silverMat);
    lip.position.z = 0.61;
    eng.add(lip);

    // Exhaust nozzle ring
    const noz = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.19, 0.32, 24), darkMat);
    noz.rotation.x = Math.PI / 2; noz.position.z = -0.72;
    eng.add(noz);

    // Spinning fan blades
    const fan = new THREE.Group();
    fan.position.z = 0.44;
    const spinner = new THREE.Mesh(new THREE.ConeGeometry(0.095, 0.24, 16), silverMat);
    spinner.rotation.x = Math.PI / 2; spinner.position.z = 0.08;
    fan.add(spinner);
    const bladeGeo = new THREE.BoxGeometry(0.055, 0.24, 0.015);
    for (let b = 0; b < 14; b++) {
      const bl = new THREE.Mesh(bladeGeo, darkMat);
      const ang = (b / 14) * Math.PI * 2;
      bl.position.set(Math.cos(ang) * 0.15, Math.sin(ang) * 0.15, 0);
      bl.rotation.z = ang - Math.PI / 2;
      bl.rotation.y = 0.42;
      fan.add(bl);
    }
    eng.add(fan);
    fans.push(fan);

    // Glowing thrust plume behind exhaust
    const plG = new THREE.Group();
    plG.position.z = -0.88;
    const outer = new THREE.Mesh(new THREE.ConeGeometry(0.22, 1.85, 20, 1, true), exhaustMat);
    outer.rotation.x = -Math.PI / 2; outer.position.z = -0.92;
    const inner = new THREE.Mesh(new THREE.ConeGeometry(0.11, 1.25, 16, 1, true), exhaustCoreMat);
    inner.rotation.x = -Math.PI / 2; inner.position.z = -0.62;
    plG.add(outer, inner);
    eng.add(plG);
    plumes.push(plG);

    g.add(eng);
  }

  return {
    group: g,
    fans,
    plumes,
    setEngine(t, thrust = 0.6) {
      fans.forEach((f, i) => { f.rotation.z = t * (16 + thrust * 24) * (i ? -1 : 1); });
      plumes.forEach((p, i) => {
        const pulse = 0.88 + 0.18 * Math.sin(t * 32 + i * 2);
        p.scale.set(0.6 + thrust * 0.6, 0.6 + thrust * 0.6, thrust * 1.45 * pulse);
        p.visible = thrust > 0.05;
      });
    },
  };
}

/** 3D Glowing Arrow for the 4 aerodynamic forces (LIFT, WEIGHT, THRUST, DRAG) */
export function makeForceArrow(color, length = 1.9) {
  const g = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.9, roughness: 0.25 });
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.065, length * 0.72, 16), mat);
  shaft.position.y = length * 0.36;
  const head = new THREE.Mesh(new THREE.ConeGeometry(0.18, length * 0.32, 20), mat);
  head.position.y = length * 0.84;
  g.add(shaft, head);
  return g;
}

/** Bright sunlit sky world with fluffy drifting 3D clouds + crisp high-altitude streaks */
export function skySet(E) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#5BA4E5');
  scene.fog = new THREE.Fog('#9CCEF5', 18, 62);
  scene.environment = E.envMap;

  // Sky gradient dome (rich deep cobalt -> crisp sky blue -> soft horizon)
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(55, 32, 20),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: { top: { value: new THREE.Color('#0E3B7D') }, mid: { value: new THREE.Color('#2E7BD1') }, bot: { value: new THREE.Color('#A8D5F5') } },
      vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform vec3 top, mid, bot; varying vec3 vP; void main(){ float h = clamp(vP.y * 0.5 + 0.5, 0.0, 1.0); vec3 c = h < 0.5 ? mix(bot, mid, h * 2.0) : mix(mid, top, (h - 0.5) * 2.0); gl_FragColor = vec4(c, 1.0); }',
    })
  );
  scene.add(dome);

  // Balanced sunlight key + crisp sky fill (zero whiteout!)
  const sun = new THREE.DirectionalLight('#FFF1D6', 1.75);
  sun.position.set(10, 14, 10); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 38 });
  scene.add(sun);
  const rim = new THREE.DirectionalLight('#86C7FF', 0.65); rim.position.set(-10, 5, -9); scene.add(rim);
  scene.add(new THREE.HemisphereLight('#CCE6FF', '#3A5E8A', 0.48));

  // Fluffy layered 3D clouds drifting past the plane (matte soft tint, well separated from plane)
  const cloudMat = new THREE.MeshStandardMaterial({ color: '#EAF2FA', roughness: 0.96, metalness: 0.0 });
  const clouds = [];
  for (let i = 0; i < 18; i++) {
    const cg = new THREE.Group();
    const sc = 0.75 + rnd(i * 3) * 1.25;
    const puffs = 4 + Math.floor(rnd(i * 5) * 3);
    for (let p = 0; p < puffs; p++) {
      const m = new THREE.Mesh(new THREE.SphereGeometry(1.0, 14, 12), cloudMat);
      m.position.set((p - puffs / 2) * 0.85, (rnd(i * 11 + p) - 0.4) * 0.4, (rnd(i * 7 + p) - 0.5) * 0.6);
      m.scale.set(0.9 + rnd(p * 3) * 0.5, 0.52 + rnd(p * 5) * 0.30, 0.8);
      cg.add(m);
    }
    const baseZ = -28 + rnd(i * 17) * 56;
    const cx = (rnd(i * 13) - 0.5) * 28;
    // Keep clouds mostly below or far above the flight corridor so plane silhouette stays razor sharp!
    const cy = rnd(i * 19) < 0.75 ? -6.0 - rnd(i * 23) * 4.5 : 5.8 + rnd(i * 29) * 4.0;
    cg.position.set(cx, cy, baseZ);
    cg.scale.setScalar(sc);
    cg.userData = { baseZ, speed: 6 + rnd(i * 31) * 5 };
    scene.add(cg);
    clouds.push(cg);
  }

  // Fast translucent airflow streaks (visible during high-speed thrust shot!)
  const streakMat = new THREE.MeshBasicMaterial({ color: '#E0F7FF', transparent: true, opacity: 0.65, blending: THREE.AdditiveBlending, depthWrite: false });
  const streaks = [];
  for (let i = 0; i < 36; i++) {
    const st = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 2.2 + rnd(i * 4) * 2.5, 6), streakMat);
    st.rotation.x = Math.PI / 2;
    const x = (rnd(i * 9) - 0.5) * 11;
    const y = (rnd(i * 11) - 0.5) * 7;
    const baseZ = -18 + rnd(i * 13) * 36;
    st.position.set(x, y, baseZ);
    st.userData = { x, y, baseZ, speed: 22 + rnd(i * 7) * 14 };
    scene.add(st);
    streaks.push(st);
  }

  return {
    scene,
    update(t, speedMul = 1.0, showStreaks = 0.0) {
      clouds.forEach((c) => {
        let z = c.userData.baseZ - ((t * c.userData.speed * speedMul) % 52);
        if (z < -26) z += 52;
        c.position.z = z;
      });
      streaks.forEach((s) => {
        s.visible = showStreaks > 0.01;
        if (!s.visible) return;
        let z = s.userData.baseZ - ((t * s.userData.speed * speedMul) % 36);
        if (z < -18) z += 36;
        s.position.z = z;
      });
      streakMat.opacity = 0.72 * showStreaks;
    },
  };
}

/** X-Ray Aero Wind Tunnel Stage: glowing cyan airfoil + animated Bernoulli streamlines + pressure glows! */
export function airfoilStage(E) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#071726');
  scene.fog = new THREE.Fog('#071726', 10, 26);

  // Crisp subtle lab grid backdrop
  const grid = new THREE.GridHelper(24, 24, '#184A6E', '#0D2C45');
  grid.rotation.x = Math.PI / 2; grid.position.z = -3.8;
  scene.add(grid);

  const key = new THREE.DirectionalLight('#D8F6FF', 2.8); key.position.set(4, 6, 6); scene.add(key);
  const rim = new THREE.DirectionalLight('#4FD1E8', 2.2); rim.position.set(-5, -3, -2); scene.add(rim);
  scene.add(new THREE.HemisphereLight('#6CCEFF', '#0A253A', 0.9));

  // Airfoil group (can tilt nose-up for angle-of-attack!)
  const wingGroup = new THREE.Group();
  const shape = makeAirfoilShape(3.6, 0.56, 0.18);
  const geo = new THREE.ExtrudeGeometry(shape, { depth: 1.85, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.04, bevelSegments: 3 });
  geo.translate(0, 0, -0.925);

  const glassMat = new THREE.MeshPhysicalMaterial({
    color: '#4FD1E8',
    emissive: '#11698E',
    emissiveIntensity: 0.65,
    roughness: 0.18,
    metalness: 0.25,
    transparent: true,
    opacity: 0.72,
  });
  const foil = new THREE.Mesh(geo, glassMat);
  wingGroup.add(foil);

  // Crisp glowing wireframe edge for true X-Ray engineering look
  const edges = new THREE.LineSegments(
    new THREE.EdgesGeometry(geo, 16),
    new THREE.LineBasicMaterial({ color: '#9BEFFF', transparent: true, opacity: 0.85 })
  );
  wingGroup.add(edges);

  // Pressure zone glow plates (above = LOW cyan, below = HIGH warm amber)
  const lowGlowMat = new THREE.MeshBasicMaterial({ color: '#4FD1E8', transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false });
  const lowGlow = new THREE.Mesh(new THREE.SphereGeometry(1.0, 24, 16), lowGlowMat);
  lowGlow.scale.set(1.75, 0.52, 0.95); lowGlow.position.set(-0.1, 0.82, 0);
  wingGroup.add(lowGlow);

  const highGlowMat = new THREE.MeshBasicMaterial({ color: '#FF9F1C', transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false });
  const highGlow = new THREE.Mesh(new THREE.SphereGeometry(1.0, 24, 16), highGlowMat);
  highGlow.scale.set(1.75, 0.48, 0.95); highGlow.position.set(-0.1, -0.68, 0);
  wingGroup.add(highGlow);

  // Upward pushing arrows under the wing (appear during pressure & lift reveal!)
  const pushArrows = [];
  for (let i = -2; i <= 2; i++) {
    const arr = makeForceArrow('#FF9F1C', 0.95);
    arr.position.set(i * 0.58 - 0.15, -1.42, 0.35);
    wingGroup.add(arr);
    pushArrows.push(arr);
  }
  const bigLift = makeForceArrow('#4FD1E8', 1.85);
  bigLift.position.set(-0.1, 0.65, 0.35);
  wingGroup.add(bigLift);

  scene.add(wingGroup);

  // Animated Bernoulli streamlines flowing LEFT -> RIGHT around the airfoil!
  const streamBeads = [];
  const fastMat = new THREE.MeshBasicMaterial({ color: '#5AEBFF' });
  const slowMat = new THREE.MeshBasicMaterial({ color: '#FFB84D' });
  const beadGeo = new THREE.CapsuleGeometry(0.036, 0.24, 4, 8);
  beadGeo.rotateZ(Math.PI / 2);

  const laneY = [-1.15, -0.82, -0.48, 0.38, 0.72, 1.08, 1.45];
  laneY.forEach((ly, li) => {
    const isUpper = ly > 0;
    const count = isUpper ? 9 : 7;
    for (let b = 0; b < count; b++) {
      const m = new THREE.Mesh(beadGeo, isUpper ? fastMat : slowMat);
      scene.add(m);
      streamBeads.push({ mesh: m, ly, isUpper, phase: b / count, zOff: (li % 2 ? 0.35 : -0.35) });
    }
  });

  // Subtle ribbon lines showing airflow paths
  const makeLaneLine = (ly, color) => {
    const pts = [];
    for (let i = 0; i <= 40; i++) {
      const x = -4.2 + (i / 40) * 8.4;
      pts.push(new THREE.Vector3(x, ly, 0));
    }
    const g = new THREE.BufferGeometry().setFromPoints(pts);
    const l = new THREE.Line(g, new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.28 }));
    scene.add(l);
    return { line: l, ly };
  };
  const laneLines = laneY.map((ly) => makeLaneLine(ly, ly > 0 ? '#5AEBFF' : '#FFB84D'));

  function flowY(x, ly, tilt = 0) {
    // Smooth deflection up over the cambered top & downward wake wash behind trailing edge!
    const bump = Math.exp(-Math.pow((x + 0.25) / 1.55, 2));
    const downwash = Math.max(0, (x - 0.3) / 3.5) * (0.28 + tilt * 3.2);
    if (ly > 0) {
      return ly + bump * (0.58 + tilt * 0.7) / (0.65 + ly * 0.55) - downwash * 0.85;
    }
    return ly - bump * 0.22 / (0.8 + Math.abs(ly) * 0.6) - downwash * 1.15;
  }

  return {
    scene,
    wingGroup,
    update(t, { tiltDeg = 6, fastBoost = 1.0, pressureGlow = 0.0, showArrows = 0.0, liftArrow = 0.0 } = {}) {
      const tilt = (tiltDeg * Math.PI) / 180;
      // Rotate wing nose-up (leading edge is on -X side, so -Z rotation raises -X nose UP!)
      wingGroup.rotation.z = -tilt;

      lowGlowMat.opacity = 0.55 * pressureGlow;
      highGlowMat.opacity = 0.52 * pressureGlow;
      pushArrows.forEach((a, i) => {
        const s = Math.max(0, Math.min(1, showArrows * 1.2 - i * 0.06));
        a.visible = s > 0.01;
        a.scale.setScalar(s);
        a.position.y = -1.42 + Math.sin(t * 6 + i) * 0.05;
      });
      bigLift.visible = liftArrow > 0.01;
      bigLift.scale.setScalar(liftArrow);

      // Update ribbon lines for live tilt deflection
      laneLines.forEach(({ line, ly }) => {
        const pos = line.geometry.attributes.position;
        for (let i = 0; i <= 40; i++) {
          const x = -4.2 + (i / 40) * 8.4;
          pos.setXYZ(i, x, flowY(x, ly, tilt), 0);
        }
        pos.needsUpdate = true;
      });

      // Animate beads: upper airflow rushes FASTER than lower airflow!
      streamBeads.forEach((b) => {
        const speed = b.isUpper ? 0.56 * fastBoost : 0.30;
        const u = (b.phase + t * speed) % 1.0;
        const x = -4.2 + u * 8.4;
        const y = flowY(x, b.ly, tilt);
        const yNext = flowY(x + 0.15, b.ly, tilt);
        b.mesh.position.set(x, y, 0.25 + b.zOff * 0.35);
        b.mesh.rotation.z = Math.atan2(yNext - y, 0.15);
        const stretch = b.isUpper && x > -1.8 && x < 1.6 ? 1.35 * fastBoost : 1.0;
        b.mesh.scale.set(stretch, 1, 1);
      });
    },
  };
}

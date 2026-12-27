// HOW DOES AN AEROPLANE FLY? — 30-second vertical 9:16 3D Reel (Deep Dive 3D).
import * as THREE from 'three';
import { W, H, clamp, lerp, seg, eo, eio, eob } from './core/lib.js';
import { L, Wd } from './core/timing.js';
import { camera } from './core/engine.js';
import { buildPlane, makeForceArrow, skySet, airfoilStage } from './core/aeroplane.js';
import { label, pill } from './core/look2d.js';

const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const lerpV = (a, b, k) => a.clone().lerp(b, k);
function screen(p, cam) { const v = p.clone().project(cam); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]; }

export function buildShots(E) {
  const S = [], CUES = [], add = (o) => (S.push(o), o), cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);
  const cam = camera(42);

  const SKY_LOOK = { aperture: 0.0, bloom: 0.14, bloomThreshold: 0.96, exposure: 0.80, vignette: 0.24, grain: 0.012, warm: 0.02 };
  const XRAY_LOOK = { aperture: 0.0, bloom: 0.52, bloomThreshold: 0.45, exposure: 0.95, vignette: 0.38, grain: 0.012, warm: -0.03 };

  // Build Sky world + Hero Aeroplane + 4 Force Arrows
  const SKY = skySet(E);
  const plane = buildPlane();
  SKY.scene.add(plane.group);

  const forceGroup = new THREE.Group();
  const arrLift = makeForceArrow('#4FD1E8', 2.3);
  const arrWeight = makeForceArrow('#FF4D5A', 2.1); arrWeight.rotation.z = Math.PI;
  const arrThrust = makeForceArrow('#FFB84D', 2.2); arrThrust.rotation.x = Math.PI / 2; arrThrust.position.set(0, 0, 1.4);
  const arrDrag = makeForceArrow('#A78BFA', 1.9); arrDrag.rotation.x = -Math.PI / 2; arrDrag.position.set(0, 0, -1.6);
  forceGroup.add(arrLift, arrWeight, arrThrust, arrDrag);
  plane.group.add(forceGroup);

  // Build X-Ray Airfoil Wind Tunnel stage
  const AIR = airfoilStage(E);

  const resetPlane = () => {
    plane.group.position.set(0, 0, 0);
    plane.group.rotation.set(0, 0, 0);
    forceGroup.visible = false;
    [arrLift, arrWeight, arrThrust, arrDrag].forEach((a) => a.scale.setScalar(1));
  };

  // 1 · HOOK: Giant metal airplane soaring through sunlit clouds
  {
    const st = cut(0);
    add({
      id: 'S01', at: st, note: 'hero jet soaring through clouds, slow dramatic orbit',
      draw(lt, d, t, blit) {
        resetPlane();
        SKY.update(t, 1.0, 0.2);
        plane.setEngine(t, 0.55);
        plane.group.position.y = Math.sin(t * 1.4) * 0.14;
        plane.group.rotation.z = Math.sin(t * 0.9) * 0.08 - 0.06;
        plane.group.rotation.x = -0.05;
        cam.position.copy(lerpV(V3(7.6, 2.8, 11.8), V3(5.8, 2.0, 9.6), eio(lt / d)));
        cam.lookAt(0, 0.0, 0);
        E.render(SKY.scene, cam, SKY_LOOK); blit();
        pill('HOW DOES IT FLY?', 540, 290, eob(seg(lt, 0.15, 0.45)), '#FFD43B', 'rgba(10,18,32,0.85)', 54);
      },
    });
    cue(st + 0.05, 'whoosh', { dur: 0.7 });
  }

  // 2 · Four invisible forces pulling at once
  {
    const st = cut(1);
    add({
      id: 'S02', at: st, note: '4 glowing 3D force arrows pop in around plane',
      draw(lt, d, t, blit) {
        resetPlane();
        SKY.update(t, 0.85, 0.1);
        plane.setEngine(t, 0.65);
        forceGroup.visible = true;
        arrLift.scale.setScalar(eob(seg(lt, 0.05, 0.35)));
        arrWeight.scale.setScalar(eob(seg(lt, 0.28, 0.58)));
        arrThrust.scale.setScalar(eob(seg(lt, 0.50, 0.80)));
        arrDrag.scale.setScalar(eob(seg(lt, 0.72, 1.02)));

        cam.position.copy(lerpV(V3(12.2, 2.2, 2.8), V3(10.8, 2.0, 4.2), eio(lt / d)));
        cam.lookAt(0, 0.0, -0.2);
        E.render(SKY.scene, cam, SKY_LOOK); blit();

        label('LIFT', 540, 340, ...screen(V3(0, 2.25, 0), cam), eob(seg(lt, 0.12, 0.4)));
        label('WEIGHT', 540, 1180, ...screen(V3(0, -2.05, 0), cam), eob(seg(lt, 0.36, 0.62)));
        label('THRUST', 240, 680, ...screen(V3(0, 0, 3.15), cam), eob(seg(lt, 0.56, 0.82)));
        label('DRAG', 840, 680, ...screen(V3(0, 0, -3.15), cam), eob(seg(lt, 0.76, 1.02)));
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.15, 'pop', { gain: 0.6 });
    cue(st + 0.38, 'pop', { gain: 0.6 });
    cue(st + 0.60, 'pop', { gain: 0.6 });
    cue(st + 0.82, 'pop', { gain: 0.6 });
  }

  // 3 · Jet engines blast air backward
  {
    const st = cut(2);
    add({
      id: 'S03', at: st, note: 'dramatic close-up on spinning turbofan engine & glowing plume',
      draw(lt, d, t, blit) {
        resetPlane();
        SKY.update(t, 1.8, 0.7);
        const surge = lerp(0.65, 1.25, eo(clamp(lt / d)));
        plane.setEngine(t, surge);
        cam.position.copy(lerpV(V3(4.5, -0.35, -3.8), V3(4.0, -0.3, -2.9), eio(lt / d)));
        cam.lookAt(1.45, -0.44, -0.35);
        E.render(SKY.scene, cam, { ...SKY_LOOK, bloom: 0.36, bloomThreshold: 0.78 }); blit();
        pill('THRUST →', 540, 300, eob(seg(lt, 0.12, 0.4)), '#FFB84D', 'rgba(10,18,32,0.86)', 58);
      },
    });
    cue(st, 'whoosh', { dur: 0.5 });
    cue(st + 0.1, 'slide', { dur: cut(3) - st, gain: 0.75 });
  }

  // 4 · Shoves the whole plane forward at massive speed
  {
    const st = cut(3);
    add({
      id: 'S04', at: st, note: 'fast chase view with whipping airflow streaks & 550 MPH pill',
      draw(lt, d, t, blit) {
        resetPlane();
        SKY.update(t, 3.0, 1.0);
        plane.setEngine(t, 1.25);
        plane.group.rotation.z = Math.sin(t * 2.5) * 0.04;
        plane.group.position.z = lerp(-0.8, 0.6, eo(lt / d));
        cam.position.copy(lerpV(V3(6.8, 2.3, -9.8), V3(5.2, 1.5, -7.8), eio(lt / d)));
        cam.lookAt(0, 0.0, 0.4);
        E.render(SKY.scene, cam, { ...SKY_LOOK, bloom: 0.25, bloomThreshold: 0.85 }); blit();
        pill('550 MPH', 540, 300, eob(seg(lt, 0.15, 0.4)), '#7CF29A', 'rgba(10,18,32,0.86)', 64);
      },
    });
    cue(st, 'zip', { gain: 0.7 });
    cue(st + 0.18, 'pop', { gain: 0.55 });
  }

  // 5 · Magic trick inside the wing (cut to X-Ray Aero Wind Tunnel!)
  {
    const st = cut(4);
    add({
      id: 'S05', at: st, note: 'cut to glowing cyan X-Ray airfoil cross-section',
      draw(lt, d, t, blit) {
        AIR.update(t, { tiltDeg: 4, fastBoost: 1.0, pressureGlow: 0.0, showArrows: 0.0, liftArrow: 0.0 });
        cam.position.copy(lerpV(V3(0.4, 0.4, 12.2), V3(0.0, 0.3, 10.6), eio(lt / d)));
        cam.lookAt(0, 0.0, 0);
        E.render(AIR.scene, cam, XRAY_LOOK); blit();
        pill('AIRFOIL CROSS-SECTION', 540, 290, eob(seg(lt, 0.15, 0.45)), '#4FD1E8', 'rgba(7,23,38,0.88)', 46);
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.15, 'sparkle', { dur: 0.9, gain: 0.45 });
  }

  // 6 · Curved top forces air to rush over faster
  {
    const st = cut(5);
    add({
      id: 'S06', at: st, note: 'fast cyan streamlines zip over curved upper wing surface',
      draw(lt, d, t, blit) {
        AIR.update(t, { tiltDeg: 5, fastBoost: 1.65, pressureGlow: 0.2, showArrows: 0.0, liftArrow: 0.0 });
        cam.position.copy(lerpV(V3(-0.6, 0.7, 10.8), V3(0.2, 0.65, 9.8), eio(lt / d)));
        cam.lookAt(0, 0.2, 0);
        E.render(AIR.scene, cam, XRAY_LOOK); blit();
        const [lx, ly] = screen(V3(0.0, 0.92, 0.2), cam);
        label('FASTER AIR', 540, 420, lx, ly, eob(seg(lt, 0.15, 0.45)));
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.1, 'slide', { dur: cut(6) - st, gain: 0.6 });
  }

  // 7 · Lower pressure above, higher pressure below!
  {
    const st = cut(6);
    const hiAt = Math.max(0.45, Wd('higher', 6) - st);
    add({
      id: 'S07', at: st, note: 'cyan LOW PRESSURE above, warm amber HIGH PRESSURE below with upward arrows',
      draw(lt, d, t, blit) {
        const g = eo(seg(lt, 0.05, 0.45));
        const pArr = eo(seg(lt, hiAt - 0.1, hiAt + 0.35));
        AIR.update(t, { tiltDeg: 5, fastBoost: 1.75, pressureGlow: g, showArrows: pArr, liftArrow: 0.0 });
        cam.position.copy(lerpV(V3(0.25, 0.25, 11.4), V3(-0.2, 0.2, 10.4), eio(lt / d)));
        cam.lookAt(0, 0.0, 0);
        E.render(AIR.scene, cam, { ...XRAY_LOOK, bloom: 0.62 }); blit();
        pill('LOW PRESSURE', 540, 390, eob(seg(lt, 0.1, 0.38)), '#4FD1E8', 'rgba(7,23,38,0.88)', 52);
        pill('HIGH PRESSURE ↑', 540, 1140, eob(seg(lt, hiAt - 0.1, hiAt + 0.25)), '#FFB84D', 'rgba(30,20,8,0.88)', 52);
      },
    });
    cue(st, 'pop', { gain: 0.6 });
    cue(st + hiAt, 'sparkle', { dur: 0.9, gain: 0.55 });
  }

  // 8 · Tilted wing scoops air downward (Angle of Attack!)
  {
    const st = cut(7);
    add({
      id: 'S08', at: st, note: 'wing pitches nose-up, deflecting airflow ribbons downward',
      draw(lt, d, t, blit) {
        const tilt = lerp(5, 16, eo(seg(lt, 0.1, 0.9)));
        AIR.update(t, { tiltDeg: tilt, fastBoost: 1.85, pressureGlow: 0.65, showArrows: 0.9, liftArrow: eo(seg(lt, 0.4, 0.85)) });
        cam.position.copy(lerpV(V3(-0.4, 0.35, 11.8), V3(0.45, 0.25, 11.2), eio(lt / d)));
        cam.lookAt(0.2, 0.0, 0);
        E.render(AIR.scene, cam, { ...XRAY_LOOK, bloom: 0.58 }); blit();
        const [lx, ly] = screen(V3(2.2, -0.95, 0.0), cam);
        label('AIR DEFLECTED DOWN', 540, 1150, lx, ly, eob(seg(lt, 0.25, 0.55)));
        pill('ANGLE OF ATTACK', 540, 300, eob(seg(lt, 0.12, 0.4)), '#FFD43B', 'rgba(7,23,38,0.88)', 48);
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.35, 'pop', { gain: 0.6 });
  }

  // 9 · ENDING: So air pushes the wing up, lifting hundreds of tons into the clouds!
  {
    const st = cut(8);
    add({
      id: 'S09', at: st, note: 'triumphant sunlit climb through clouds with giant LIFT arrow',
      draw(lt, d, t, blit) {
        resetPlane();
        SKY.update(t, 2.2, 0.85);
        plane.setEngine(t, 1.35);
        const climb = eo(lt / d);
        plane.group.rotation.x = lerp(-0.08, -0.34, climb);
        plane.group.rotation.z = lerp(0.08, -0.14, climb);
        plane.group.position.y = lerp(-0.4, 1.45, climb);

        forceGroup.visible = true;
        arrWeight.visible = false; arrDrag.visible = false; arrThrust.visible = false;
        arrLift.scale.setScalar(eob(seg(lt, 0.05, 0.45)) * 1.15);

        cam.position.copy(lerpV(V3(8.2, -1.6, 11.4), V3(6.8, -0.4, 9.8), eio(lt / d)));
        cam.lookAt(0, lerp(0.0, 1.15, climb), 0);
        E.render(SKY.scene, cam, { ...SKY_LOOK, bloom: 0.22, bloomThreshold: 0.88 }); blit();
        pill('LIFT > WEIGHT ✓', 540, 310, eob(seg(lt, 0.2, 0.5)), '#7CF29A', 'rgba(10,18,32,0.86)', 58);
      },
    });
    cue(st, 'whoosh', { dur: 0.65 });
    cue(st + 0.22, 'sparkle', { dur: 1.5, gain: 0.65 });
  }

  return { shots: S, cues: CUES };
}

// What stands between the eye and the player opens up with a ragged edge, so the camera never has to squeeze
// into a corner. Hide: walls and roof seen from outside, gone while she is inside.
// Hide 2: the porch, gone while she is inside and it stands between the eye and her. OneSided: walls of the room, which
// only show towards the room.
float3 eye = CamRel;
float3 her = PlayerPos.xyz + float3(0.0, 0.0, 78.0) - CameraPos.xyz;
float far = length(her);
float3 way = her / max(far, 1.0);
float ahead = dot(eye, way);
float beside = length(eye - way * ahead);
float grain = Texture2DSample(HatchTex, HatchTexSampler, UV0 * 1.7).x;
float hole = (1.0 - smoothstep(Opening * 0.72, Opening, beside + (grain - 0.5) * Opening * 0.5)) * step(ahead, far - 46.0) * step(1.0, Opening);
float gone = max(hole, Hide > 1.5 ? step(ahead, far - 20.0) * Inside : Hide * Inside);
float back = OneSided * step(0.0, dot(Normal, eye));
return saturate(1.0 - max(gone, back)) > 0.42 + (grain - 0.5) * 0.5 ? 1.0 : 0.0;

// Cursor trail: a tapered smear from the previous cursor position to the
// current one, shrinking toward the cursor and fading out after a jump.

const float DURATION = 0.18;   // seconds for the trail to collapse
const float OPACITY = 0.55;    // trail opacity right after the jump
const float MIN_JUMP = 1.5;    // in cell widths; plain typing leaves no trail

// Distance from p to segment ab; h receives the position along it (0 at a, 1 at b)
float sdSegment(vec2 p, vec2 a, vec2 b, out float h) {
    vec2 pa = p - a;
    vec2 ba = b - a;
    h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h);
}

float easeOutCubic(float t) {
    float u = 1.0 - t;
    return 1.0 - u * u * u;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    fragColor = texture(iChannel0, fragCoord / iResolution.xy);

    if (iFocus == 0) return;

    // xy is the left/top corner (y grows upward), zw the size
    vec2 size = iCurrentCursor.zw;
    vec2 cur = iCurrentCursor.xy + vec2(size.x, -size.y) * 0.5;
    vec2 prev = iPreviousCursor.xy + vec2(iPreviousCursor.z, -iPreviousCursor.w) * 0.5;

    float jump = length(cur - prev);
    if (jump < size.x * MIN_JUMP) return;

    float progress = clamp((iTime - iTimeCursorChange) / DURATION, 0.0, 1.0);
    if (progress >= 1.0) return;

    // The tail slides toward the cursor while the whole trail fades
    vec2 tail = mix(prev, cur, easeOutCubic(progress));
    if (length(cur - tail) < 1.0) return;

    float h;
    float d = sdSegment(fragCoord, tail, cur, h);
    float radius = mix(0.15, 0.5, h) * min(size.x, size.y);
    float mask = 1.0 - smoothstep(radius - 1.0, radius + 1.0, d);

    float alpha = mask * OPACITY * (1.0 - progress) * h;
    fragColor.rgb = mix(fragColor.rgb, iCursorColor, alpha);
}

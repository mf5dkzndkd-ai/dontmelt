// Draws a picture out of colored blocks, balls and cylinders: shadows, soft corners, soft edges. One thread, no libraries, eight pixels at a time.
// Built three times (see build.sh), so it runs on whatever computer the website is given. The last part is for the sounds.
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long long u64;
typedef float f8 __attribute__((vector_size(32))); typedef int i8 __attribute__((vector_size(32))); typedef unsigned q8 __attribute__((vector_size(32))); typedef u16 h8 __attribute__((vector_size(16))); typedef u16 h16 __attribute__((vector_size(32)));
#define MAXW 1080
#define MAXH 1920
#define SS 2         /* each pixel is looked at 2 x 2 times */
#define MAXP 9000    /* blocks in one picture */
#define MAXV 600000  /* corners of their faces */
#define SN 1536      /* the shadow map */
#define BAND 16      /* rows that are colored together */
#define STILE 32     /* the shadow map in squares, to know which parts of it changed */
typedef struct { float x, y, z; } V; typedef struct { f8 x, y, z; } V8;
#define I static inline __attribute__((always_inline, overloadable))
// ---- one at a time
I V v(float x, float y, float z) { V r = {x, y, z}; return r; }
I V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
I V sub(V a, V b) { return v(a.x - b.x, a.y - b.y, a.z - b.z); }
I V mul(V a, float s) { return v(a.x * s, a.y * s, a.z * s); }
I float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
I V cross(V a, V b) { return v(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
I float sq(float x) { return __builtin_sqrtf(x); }
I float ab(float x) { return __builtin_fabsf(x); }
I float fl(float x) { return __builtin_floorf(x); }
I float mn(float a, float b) { return a < b ? a : b; }
I float mx(float a, float b) { return a > b ? a : b; }
I int im(int a, int b) { return a < b ? a : b; }
I int ix(int a, int b) { return a > b ? a : b; }
I float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
I V norm(V a) { float l = dot(a, a); return l > 1e-20f ? mul(a, 1 / sq(l)) : v(0, 1, 0); }
I V mix(V a, V b, float t) { return add(a, mul(sub(b, a), t)); }
static float sn(float x) { x -= fl(x * .1591549431f + .5f) * 6.2831853072f; if (x > 1.5707963268f) x = 3.1415926536f - x; if (x < -1.5707963268f) x = -3.1415926536f - x; float q = x * x; return x * (1 + q * (-.1666666664f + q * (.0083333315f + q * (-.0001984090f + q * (.0000027526f - q * .0000000239f))))); }
static float cs(float x) { return sn(x + 1.5707963268f); }
static float h3(int x, int y, int z) { u32 h = x * 374761393u + y * 668265263u + z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffffff) * (1 / 16777216.f); }
// ---- eight at a time
I f8 B(float x) { return (f8){x, x, x, x, x, x, x, x}; }
I i8 B(int x) { return (i8){x, x, x, x, x, x, x, x}; }
I f8 ld(const float *p) { f8 r; __builtin_memcpy(&r, p, 32); return r; }
I void st(float *p, f8 a) { __builtin_memcpy(p, &a, 32); }
I f8 mn(f8 a, f8 b) { return __builtin_elementwise_min(a, b); }
I f8 mx(f8 a, f8 b) { return __builtin_elementwise_max(a, b); }
I i8 mn(i8 a, i8 b) { return __builtin_elementwise_min(a, b); }
I i8 mx(i8 a, i8 b) { return __builtin_elementwise_max(a, b); }
I f8 ab(f8 a) { return __builtin_elementwise_abs(a); }
I f8 fl(f8 a) { return __builtin_elementwise_floor(a); }
I f8 sq(f8 a) { return __builtin_elementwise_sqrt(a); }
I f8 cv(i8 a) { return __builtin_convertvector(a, f8); }
I i8 ci(f8 a) { return __builtin_convertvector(a, i8); }
I f8 sel(i8 m, f8 a, f8 b) { return (f8)(((i8)a & m) | ((i8)b & ~m)); }
I int any(i8 m) { return __builtin_reduce_or(m) != 0; }
I int all(i8 m) { return __builtin_reduce_and(m) != 0; }
I f8 sg(f8 a) { return sel(a > 0, B(1.f), B(-1.f)); }
I f8 cl(f8 x, float a, float b) { return mn(mx(x, B(a)), B(b)); }
I f8 gat(const float *p, i8 i) { return (f8){p[i[0]], p[i[1]], p[i[2]], p[i[3]], p[i[4]], p[i[5]], p[i[6]], p[i[7]]}; }
I V8 w8(f8 x, f8 y, f8 z) { V8 r = {x, y, z}; return r; }
I V8 up(V a) { return w8(B(a.x), B(a.y), B(a.z)); }
I V8 add(V8 a, V8 b) { return w8(a.x + b.x, a.y + b.y, a.z + b.z); }
I V8 sub(V8 a, V8 b) { return w8(a.x - b.x, a.y - b.y, a.z - b.z); }
I V8 mul(V8 a, f8 s) { return w8(a.x * s, a.y * s, a.z * s); }
I V8 mul(V a, f8 s) { return w8(a.x * s, a.y * s, a.z * s); }
I V8 had(V8 a, V8 b) { return w8(a.x * b.x, a.y * b.y, a.z * b.z); }
I f8 dot(V8 a, V8 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
I f8 dot(V8 a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
I V8 cross(V8 a, V8 b) { return w8(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
I V8 norm(V8 a) { return mul(a, 1 / sq(mx(dot(a, a), B(1e-20f)))); }
I V8 mix(V a, V b, f8 t) { return add(up(a), mul(sub(b, a), t)); }
I V8 sel(i8 m, V8 a, V8 b) { return w8(sel(m, a.x, b.x), sel(m, a.y, b.y), sel(m, a.z, b.z)); }
I f8 lg2(f8 x) { i8 i = (i8)x; f8 e = cv((i8)((q8)i >> 23) - 127), m = (f8)((i & 0x7fffff) | 0x3f800000); return e + (-2.786845751f + m * (5.046978611f + m * (-3.492619601f + m * (1.593975989f + m * (-.404888764f + m * .043431324f))))); }
I f8 ex2(f8 x) { x = cl(x, -126, 126); f8 i = fl(x), f = x - i; return (f8)((ci(i) + 127) << 23) * (1 + f * (.693147f + f * (.240227f + f * (.0555041f + f * (.00961813f + f * .00133336f))))); }
I f8 pw(f8 x, f8 y) { return ex2(y * lg2(mx(x, B(1e-30f)))); }
I f8 h3(i8 x, i8 y, i8 z) { q8 h = (q8)x * 374761393u + (q8)y * 668265263u + (q8)z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return cv((i8)((h ^ (h >> 16)) & 0xffffff)) * (1 / 16777216.f); }
I f8 no2(f8 x, f8 y, i8 s) { f8 a = fl(x), b = fl(y), u = x - a, w = y - b; i8 i = ci(a), j = ci(b); u = u * u * (3 - 2 * u); w = w * w * (3 - 2 * w); f8 p = h3(i, j, s), q = h3(i + 1, j, s), r = h3(i, j + 1, s), t = h3(i + 1, j + 1, s); p += (q - p) * u; r += (t - r) * u; return p + (r - p) * w; }

// one row of numbers per block: type mat - | half size 3 | rotation 9 (columns = its own axes) | position 3 | color 3 | emit gloss bevel alpha
typedef struct { int type, mat; V h, X, Y, Z, T, col; float emit, gloss, bevel, alpha, rad; } Prim;
static Prim G[MAXP];
// light: sun dir 3, sun color 3, softness, sky top 3, horizon 3, ground 3, number of extra soft lights, then dir 3 color 3 sharpness each
static V Lsd, Lsc, Ltop, Lhor, Lbot, Ld[8], Lc[8]; static float Lsoft, Ls[8]; static int Ln;
static struct { V o, f, r, u; float t, as, sx, sy, w, h; } K;
typedef struct { float x, y, w; } SV;
typedef struct { int s, n, id; } Poly;
typedef struct { int x0, y0, x1, y1; } Box; static const Box NOWHERE = {1 << 20, 1 << 20, -1, -1};
typedef struct { int l[MAXH / BAND + 1], r[MAXH / BAND + 1]; } Part; // from l up to r, in each band
static Part PD, PA, PC_, PM; static Box BS[MAXP], BM[MAXP], BS0[MAXP], BM0[MAXP]; // to draw again: blocks, corner shadows, colors, shadow map. Then where each block is, now and in the last picture
static SV VS[MAXV], VC[MAXV]; static Poly PS[MAXP * 40], PC[MAXP * 40]; static int nVS, nVC, nPS, nPC;
#define NEXT (MAXW * SS + 16)
static float D[NEXT * MAXH * SS], SM[SN * SN + 16]; static u16 ID[NEXT * MAXH * SS];
#define AS (MAXW / 2 + 32)
static float HZ_[AS * (MAXH / 2 + 2)], AO_[AS * (MAXH / 2 + 2)], AO2_[AS * (MAXH / 2 + 2)];
#define HZ (HZ_ + 16)
#define AO (AO_ + 16)
#define AO2 (AO2_ + 16)
static u16 SI_[AS * (MAXH / 2 + 2)]; static u8 SD[(SN / STILE) * (SN / STILE) + 1]; static u8 OUT[MAXW * MAXH * 3]; static float GLOW[MAXW / 4 * (MAXH / 4) * 3]; static float R0[MAXP * 25], C0[10], L0[80], M0[14]; static int n0 = -1, W0, H0;
#define SI (SI_ + 16)
static u8 TM[4104]; static V sr, su, sf, so; static float ssc; static const f8 LANE = {0, 1, 2, 3, 4, 5, 6, 7};

// fills a convex shape; w is linear on the screen (1/z, or height above the ground for the shadow map). The bigger one wins
I void grow(Part *p, int band, int l, int r) { if (l < p->l[band]) p->l[band] = l; if (r > p->r[band]) p->r[band] = r; }
I void grow(Box *b, float x, float y) { int l = (int)cl(x, -9, 9999) - 1, t = (int)cl(y, -9, 9999) - 1; b->x0 = im(b->x0, l); b->y0 = im(b->y0, t); b->x1 = ix(b->x1, l + 3); b->y1 = ix(b->y1, t + 3); }
static void fill(const SV *p, int n, int H, int stride, const Part *part, int rows, int k, float *Z, u16 *Q, int id) { // part: only there. rows: how many go in a band, k: how many looks per pixel of part
  float a = 1e9f, b = -1e9f; for (int i = 0; i < n; i++) { a = mn(a, p[i].y); b = mx(b, p[i].y); }
  int y0 = ix(0, (int)__builtin_ceilf(cl(a, -9, 99999) - .5f)), y1 = im(H - 1, (int)fl(cl(b, -9, 99999) - .5f)); const h8 ids = {id, id, id, id, id, id, id, id};
  for (int y = y0; y <= y1; y++) {
    int band = y / rows, pl = part->l[band] * k, pr = part->r[band] * k; if (pl >= pr) { y = (band + 1) * rows - 1; continue; }
    float yc = y + .5f, xl = 1e9f, xr = -1e9f, wl = 0, wr = 0;
    for (int i = 0; i < n; i++) { const SV *s = p + i, *e = p + (i + 1 == n ? 0 : i + 1); if ((s->y <= yc) == (e->y <= yc)) continue; float t = (yc - s->y) / (e->y - s->y), x = s->x + (e->x - s->x) * t, w = s->w + (e->w - s->w) * t; if (x < xl) { xl = x; wl = w; } if (x > xr) { xr = x; wr = w; } }
    if (xr <= xl) continue;
    int xa = ix(pl, (int)__builtin_ceilf(cl(xl, -9, 99999) - .5f)), xb = im(pr - 1, (int)fl(cl(xr, -9, 99999) - .5f)), x = xa; float dw = (wr - wl) / (xr - xl), w0 = wl + (.5f - xl) * dw, *d = Z + (u64)y * stride;
    if (!Q) { for (; x <= xb; x++) { float w = w0 + x * dw; d[x] = w > d[x] ? w : d[x]; } continue; }
    u16 *q = Q + (u64)y * stride; f8 w = w0 + (LANE + (float)x) * dw; const f8 step = B(8 * dw);
    for (; x + 7 <= xb; x += 8, w += step) { f8 o = ld(d + x); i8 m = w > o; if (!any(m)) continue; st(d + x, sel(m, w, o)); h8 k = __builtin_convertvector((q8)m, h8), c; __builtin_memcpy(&c, q + x, 16); c = (ids & k) | (c & ~k); __builtin_memcpy(q + x, &c, 16); }
    for (; x <= xb; x++) { float e = w0 + x * dw; if (e > d[x]) { d[x] = e; q[x] = (u16)id; } }
  }
}
static void face(const V *p, int m, int id) {
  const Prim *g = G + id; V n = cross(sub(p[1], p[0]), sub(p[2], p[0]));
  if (g->emit <= 0 && g->alpha > .5f && nVS + m < MAXV && nPS < MAXP * 40) { // its shadow
    Poly q = {nVS, m, id}; float a = 1e9f, b = -1e9f; for (int j = 0; j < m; j++) { V d = sub(p[j], so); SV s = {dot(d, sr) * ssc + SN * .5f, dot(d, su) * ssc + SN * .5f, -dot(d, sf)}; a = mn(a, s.y); b = mx(b, s.y); grow(BM + id, s.x, s.y); VS[nVS + j] = s; }
    if (b > 0 && a < SN) { nVS += m; PS[nPS++] = q; }
  }
  V c = v(0, 0, 0); for (int j = 0; j < m; j++) c = add(c, p[j]); c = mul(c, 1.f / m); if (dot(n, sub(c, g->T)) < 0) n = mul(n, -1); if (dot(n, sub(p[0], K.o)) >= 0) return;
  V cv[34]; int k = 0; float z[32]; for (int j = 0; j < m; j++) z[j] = dot(sub(p[j], K.o), K.f);
  for (int j = 0; j < m; j++) { int e = j + 1 == m ? 0 : j + 1; int a = z[j] > .15f, b = z[e] > .15f; if (a) cv[k++] = p[j]; if (a != b) cv[k++] = add(p[j], mul(sub(p[e], p[j]), (.15f - z[j]) / (z[e] - z[j]))); }
  if (k < 3 || nVC + k >= MAXV || nPC >= MAXP * 40) return;
  Poly q = {nVC, k, id};
  for (int j = 0; j < k; j++) { V d = sub(cv[j], K.o); float i = 1 / dot(d, K.f); SV s = {((dot(d, K.r) * i / (K.t * K.as) + K.sx) * .5f + .5f) * K.w, (.5f - (dot(d, K.u) * i / K.t + K.sy) * .5f) * K.h, i}; grow(BS + id, s.x, s.y); VC[nVC + j] = s; }
  PC[nPC++] = q; nVC += k;
}
static void faces(int id) {
  const Prim *g = G + id; V h = g->h, p[32];
#define AT(e1, e2, e3) add(g->T, add(add(mul(g->X, (e1) * h.x), mul(g->Y, (e2) * h.y)), mul(g->Z, (e3) * h.z)))
#define QUAD(a, b, c, d) { p[0] = a; p[1] = b; p[2] = c; p[3] = d; face(p, 4, id); }
#define TRI(a, b, c) { p[0] = a; p[1] = b; p[2] = c; face(p, 3, id); }
  if (g->type == 0) { static const u8 q[6][4] = {{0,4,6,2},{1,3,7,5},{0,1,5,4},{2,6,7,3},{0,2,3,1},{4,5,7,6}}; V c[8]; for (int i = 0; i < 8; i++) c[i] = AT(i & 1 ? 1 : -1, i & 2 ? 1 : -1, i & 4 ? 1 : -1); for (int i = 0; i < 6; i++) QUAD(c[q[i][0]], c[q[i][1]], c[q[i][2]], c[q[i][3]]) }
  else if (g->type == 1) { enum { A = 28, J = 14 }; static float ca[A + 1], sa[A + 1], cb[J + 1], sb[J + 1]; static int ok; if (!ok) { for (int i = 0; i <= A; i++) { ca[i] = cs(6.2831853f * i / A); sa[i] = sn(6.2831853f * i / A); } for (int i = 0; i <= J; i++) { cb[i] = cs(3.1415927f * i / J); sb[i] = sn(3.1415927f * i / J); } ok = 1; }
#define SP(i, j) add(g->T, mul(v(ca[i] * sb[j], cb[j], sa[i] * sb[j]), g->rad * 1.004f))
    for (int j = 0; j < J; j++) for (int i = 0; i < A; i++) QUAD(SP(i, j), SP(i, j + 1), SP(i + 1, j + 1), SP(i + 1, j)) }
  else if (g->type == 2) { enum { A = 24 }; V a[A], b[A]; float r = mn(h.y, h.z); for (int i = 0; i < A; i++) { float t = 6.2831853f * i / A; V o = add(mul(g->Y, cs(t) * r), mul(g->Z, sn(t) * r)); a[i] = add(sub(g->T, mul(g->X, h.x)), o); b[i] = add(add(g->T, mul(g->X, h.x)), o); } face(a, A, id); face(b, A, id); for (int i = 0; i < A; i++) { int j = (i + 1) % A; QUAD(a[i], a[j], b[j], b[i]) } }
  else if (g->type == 3) { V a = AT(-1, -1, -1), b = AT(1, -1, -1), c = AT(-1, -1, 1), d = AT(1, -1, 1), e = AT(-1, 1, 1), k = AT(1, 1, 1); QUAD(a, b, d, c) QUAD(c, d, k, e) QUAD(a, e, k, b) TRI(a, c, e) TRI(b, k, d) }
  else { V a = AT(-1, -1, -1), b = AT(1, -1, -1), c = AT(-1, -1, 1), d = AT(1, -1, 1), e = AT(1, 1, -1); QUAD(a, b, d, c) TRI(b, e, d) TRI(a, e, b) TRI(a, c, e) TRI(c, d, e) }
}

// the darker corners, found on a half-size copy of the depths. ar: how far they reach. Also finds out which squares of the shadow map each spot looks at
static void corners(int W, int H, int stride, float ar) {
  int aw = W / 2, ah = H / 2, nb = H / BAND; static float ox[4][12][8], oy[4][12][8]; static int ok;
  if (!ok) { ok = 1; for (int y = 0; y < 4; y++) for (int x = 0; x < 8; x++) { float a = h3(x & 3, y, 5) * 6.2832f; for (int i = 0; i < 12; i++) { float r = sq((i + .5f) / 12), t = a + i * 2.39996f; ox[y][i][x] = cs(t) * r; oy[y][i][x] = sn(t) * r; } } }
  float ax0 = (1.f / W * 2 - 1 - K.sx) * K.t * K.as, ax1 = 4.f / W * K.t * K.as, ay0 = (1 - 2.f / H - K.sy) * K.t, ay1 = -4.f / H * K.t, k = ar / K.t * ah * .5f, far = 1.96f * ar * ar, iar = 1 / ar, top = 0; V so_ = sub(K.o, so);
  for (int y = 0; y < ah; y++) { int l = PD.l[y / 8] / 2, r = PD.r[y / 8] / 2; float *z = HZ + y * AS; if (l < r) { const float *d = D + (u64)((2 * y + 1) * SS) * stride; for (int x = l; x < r; x++) z[x] = d[(2 * x + 1) * SS]; for (int x = 0; x < 10; x++) { z[-1 - x] = z[0]; z[aw + x] = z[aw - 1]; }
      for (int x = l; x < r; x += 4) { float iz = z[x + 1], i = 1 / mx(iz, 1e-6f); V d = add(so_, mul(add(K.f, add(mul(K.r, ax0 + ax1 * (x + 1)), mul(K.u, ay0 + ay1 * y))), i)); float a = dot(d, sr) * ssc + SN * .5f, b = dot(d, su) * ssc + SN * .5f; SI[y * AS + x / 4] = iz > 0 && a >= 0 && b >= 0 && a < SN && b < SN ? (int)b / STILE * (SN / STILE) + (int)a / STILE : (SN / STILE) * (SN / STILE); } }
    for (int x = 0; x < aw; x++) top = z[x] > top ? z[x] : top; }
  int reach = (int)mn(k * top, 60) + 3, up_ = (reach + 7) / 8; for (int b = 0; b < nb; b++) { PA.l[b] = W; PA.r[b] = 0; } for (int b = 0; b < nb; b++) if (PD.l[b] < PD.r[b]) for (int c = ix(0, b - up_); c <= im(nb - 1, b + up_); c++) grow(&PA, c, ix(0, PD.l[b] - 2 * reach) & ~15, im(W, (PD.r[b] + 2 * reach + 15) & ~15));
  for (int y = 0; y < ah; y++) for (int x = PA.l[y / 8] / 2; x < PA.r[y / 8] / 2; x += 8) {
    int q = y * AS + x; f8 iz = ld(HZ + q), R = mn(k * iz, B(60.f)); i8 on = (iz > 0) & (R >= 1.5f); if (!any(on)) { st(AO + q, B(1.f)); continue; }
    f8 fx = LANE + (float)x, X = ax0 + ax1 * fx, z = 1 / mx(iz, B(1e-6f)); float Y = ay0 + ay1 * y; V8 p = w8(X * z, Y * z, z), e[2];
    for (int a = 0; a < 2; a++) {
      f8 za = ld(HZ + (a ? im(y + 1, ah - 1) * AS + x : q + 1)), zb = ld(HZ + (a ? ix(y - 1, 0) * AS + x : q - 1)); i8 m = ab(za - iz) < ab(zb - iz); f8 s = sel(m, B(1.f), B(-1.f)), zz = 1 / mx(sel(m, za, zb), B(1e-5f));
      e[a] = mul(sub(w8((a ? X : X + ax1 * s) * zz, (a ? Y + ay1 * s : B(Y)) * zz, zz), p), s);
    }
    V8 n = norm(cross(e[0], e[1])); n = mul(n, sel(dot(n, p) > 0, B(-1.f), B(1.f))); f8 s = B(0.f);
    for (int i = 0; i < 12; i++) {
      i8 xx = ci(fx + ld(ox[y & 3][i]) * R + 64) - 64, yy = ci((float)y + ld(oy[y & 3][i]) * R + 64) - 64, in = (xx >= 0) & (yy >= 0) & (xx < aw) & (yy < ah);
      f8 z2 = gat(HZ, mn(mx(yy, B(0)), B(ah - 1)) * AS + mn(mx(xx, B(0)), B(aw - 1))); in &= z2 > 0; f8 zz = 1 / mx(z2, B(1e-6f)); V8 d = sub(w8((ax0 + ax1 * cv(xx)) * zz, (ay0 + ay1 * cv(yy)) * zz, zz), p); f8 l2 = dot(d, d); in &= (l2 > 1e-8f) & (l2 < far);
      f8 l = sq(l2), c = dot(d, n) / mx(l, B(1e-6f)) - .08f; s += sel(in & (c > 0), c * cl(1.4f - l * iar, 0, 1), B(0.f));
    }
    st(AO + q, sel(on, cl(1 - (1.9f / 12) * s, 0, 1), B(1.f)));
  }
  for (int y = 0; y < ah; y++) if (PA.l[y / 8] < PA.r[y / 8]) { float *z = AO + y * AS; for (int x = 0; x < 10; x++) { z[-1 - x] = z[0]; z[aw + x] = z[aw - 1]; } }
  for (int y = 0; y < ah; y++) { int l = PA.l[y / 8] / 2, r = PA.r[y / 8] / 2; float *z = AO2 + y * AS; if (l >= r) continue; // made smooth. Where it is not what it was, the colors have to be worked out again
    for (int x = l; x < r; x += 8) { int q = y * AS + x; f8 iz = ld(HZ + q), v = B(1.f); if (any(iz > 0)) { f8 s = B(0.f), t = s, lo = iz * .97f, hi = iz * 1.03f; for (int j = -1; j <= 2; j++) { if (y + j < 0 || y + j >= ah) continue; for (int i = -1; i <= 2; i++) { int o = q + j * AS + i; f8 z2 = ld(HZ + o), e = sel((z2 > lo) & (z2 < hi), B(1.f), B(.02f)); s += ld(AO + o) * e; t += e; } } v = sel(iz > 0, s / t, B(1.f)); }
      if (any(ab(v - ld(AO2 + q)) > .012f)) grow(&PC_, y / 8, 2 * x, im(W, 2 * x + 16)); st(AO2 + q, v); }
    for (int x = 0; x < 10; x++) { z[-1 - x] = z[0]; z[aw + x] = z[aw - 1]; } }
}

// ---- the color of eight points on one block. a, b: how far right and up of the middle, times depth
static const float *M; static float BX[10], BY[10];
static V8 sky(V8 d) { i8 u = d.y > 0; f8 t = pw(sel(u, d.y, mn(B(1.f), d.y * -2.5f)), sel(u, B(.55f), B(.6f))); V8 c = sel(u, mix(Lhor, Ltop, t), mix(Lhor, Lbot, t)); for (int i = 0; i < Ln; i++) { f8 k = dot(d, Ld[i]); c = add(c, mul(Lc[i], sel(k > 0, ex2(1.442695f * Ls[i] * (k - 1)), B(0.f)))); } return c; }
static void shade(int id, f8 a, f8 b, f8 iz, f8 ao, f8 ca, f8 sa, V8 *out, V8 *glow) {
  V8 dir = add(up(K.f), add(mul(K.r, a), mul(K.u, b))), d = norm(dir); *glow = up(v(0, 0, 0)); if (id == MAXP) { *out = sky(d); return; }
  const Prim *g = G + id; f8 dist = 1 / iz; V8 P = add(up(K.o), mul(dir, dist)), O = sub(P, up(g->T)), p = w8(dot(O, g->X), dot(O, g->Y), dot(O, g->Z)), nl, n; const f8 zero = B(0.f), one = B(1.f);
  // its own direction there, before the edges are made soft
  if (g->type == 1) nl = n = norm(p);
  else if (g->type == 2) {
    f8 q = sq(p.y * p.y + p.z * p.z), iq = 1 / mx(q, B(1e-6f)); float r = mn(g->h.y, g->h.z), e = mn(g->bevel, .4f * mn(r, g->h.x)); i8 end = g->h.x - ab(p.x) < r - q; nl = n = w8(sel(end, sg(p.x), zero), sel(end, zero, p.y * iq), sel(end, zero, p.z * iq));
    if (e > 0) { f8 dr = r - q, w = sel(end & (dr < e), (1 - mx(dr, zero) / e) * iq, zero), dx = g->h.x - ab(p.x); n.y += p.y * w; n.z += p.z * w; n.x += sel(~end & (dx < e), sg(p.x) * (1 - mx(dx, zero) / e), zero); }
  } else {
    V8 e = w8(g->h.x - ab(p.x), g->h.y - ab(p.y), g->h.z - ab(p.z)); i8 k = e.y < e.x; f8 m = sel(k, e.y, e.x); nl = w8(sel(k, zero, sg(p.x)), sel(k, sg(p.y), zero), zero); k = e.z < m; m = sel(k, e.z, m); nl = sel(k, w8(zero, zero, sg(p.z)), nl);
    if (g->type > 2) { V ih = v(1 / g->h.x, 1 / g->h.y, 1 / g->h.z), s = g->type == 3 ? v(0, ih.y, -ih.z) : v(-ih.x, ih.y, 0); for (int i = 0; i < (g->type == 4 ? 2 : 1); i++) { if (i) s = v(0, ih.y, ih.z); f8 q = dot(p, s) * (-1 / sq(dot(s, s))); k = q < m; m = sel(k, q, m); nl = sel(k, up(norm(s)), nl); } }
    n = nl; const float *ph = &g->h.x; f8 *pn = &n.x, *pp = &p.x, *pl = &nl.x; float amt = g->type ? .5f : 1.f;
    for (int i = 0; i < 3; i++) { float r = mn(g->bevel, .4f * ph[i]); if (r <= 0) continue; f8 dd = ph[i] - ab(pp[i]); pn[i] += sel((ab(pl[i]) <= .5f) & (dd < r), sg(pp[i]) * (1 - mx(dd, zero) * (1 / r)) * amt, zero); }
  }
  n = norm(add(add(mul(g->X, n.x), mul(g->Y, n.y)), mul(g->Z, n.z)));
  V8 c = up(g->col), r; float gloss = g->gloss; f8 q = one;
  if (g->mat == 2) { f8 hh = sel(ab(nl.y) > .5f, p.z, p.y), k = hh / 1.35f, f = fl(k), e = mn(k - f, 1 - k + f) * 1.35f; i8 i = ci(f); q = (.82f + .28f * no2((p.x + p.z) * .6f, hh * 5, i * 7) + .08f * h3(i, B(3), B(1))) * sel(e < .05f, B(.55f), one); } // planks
  else if (g->mat == 3) q = .93f + .054f * no2(P.x * 1.7f + P.y, P.z * 1.7f, B(1)) + .036f * no2(P.x * 6 + P.y * 5, P.z * 6, B(2));
  else if (g->mat == 5) q = .75f + .2f * no2(p.x * 1.1f + p.y, p.z * 1.1f + p.y, B(3)) + .2f * no2(p.x * 3.1f + p.y * 3, p.z * 3.1f - p.y, B(4));
  else if (g->mat == 6 || g->mat == 7) q = .82f + .15f * no2(P.x * .9f + P.y, P.z * .9f, B(5)) + .15f * no2(P.x * 4 + P.y * 3, P.z * 4, B(6));
  else if (g->mat == 4) gloss = mx(gloss, .5f);
  c = mul(c, q); f8 ndv = mx(zero, -dot(n, d));
  if (g->emit > 0) { r = mul(g->type == 1 ? had(c, w8(.86f + .16f * ndv, .34f + .70f * ndv, .2f + .85f * ndv)) : mul(c, .86f + .1f * n.y + .1f * ndv), B(g->emit)); *glow = mul(r, B(.5f)); }
  else {
    f8 nd = dot(n, Lsd), sh = zero;
    if (any(nd > 0) && Lsc.x + Lsc.y + Lsc.z > 0) {
      V8 s = sub(add(P, mul(n, B(.06f))), up(so)); f8 x = dot(s, sr) * ssc + SN * .5f, y = dot(s, su) * ssc + SN * .5f, z = .05f + .12f * (1 - nd) - dot(s, sf); i8 off = (x < 3) | (y < 3) | (x > SN - 4) | (y > SN - 4); x = cl(x, 0, SN - 1); y = cl(y, 0, SN - 1); float R = mx(1.2f, Lsoft * ssc * 2.2f); i8 hit = B(0), four = hit;
      for (int i = 0; i < 10; i++) { if (i == 4) { four = hit; if (all((hit == 0) | (hit == -4))) break; } int k = 9 - i; i8 xx = mn(ci(cl(x + (ca * BX[k] - sa * BY[k]) * R, 0, SN - 1)), B(SN - 1)), yy = mn(ci(cl(y + (sa * BX[k] + ca * BY[k]) * R, 0, SN - 1)), B(SN - 1)); hit += gat(SM, yy * SN + xx) <= z; } // four outer looks agree: done
      sh = sel(four == 0, zero, sel(four == -4, one, cv(hit) * -.1f)); sh = sel(off, one, sh); sh = sel(nd > 0, sh, zero);
    }
    V8 am = mix(Lbot, mix(Lhor, Ltop, .6f), n.y * .5f + .5f); for (int i = 0; i < Ln; i++) am = add(am, mul(Lc[i], mx(zero, dot(n, Ld[i])) * (.9f / (1 + Ls[i] * .12f))));
    r = had(c, add(mul(am, ao * ao * .35f + ao * .65f), mul(Lsc, nd * sh)));
    if (gloss > 0) { f8 s = dot(n, norm(sub(up(Lsd), d))); i8 on = (s > .9f) & (sh > 0); if (any(on)) r = add(r, mul(Lsc, sel(on, sh * pw(s, B(40 + 400 * gloss)), zero) * (gloss * (1.2f + 3 * gloss)))); }
    f8 f = 1 - ndv; f *= f; f *= f; r = add(r, mul(mix(Lhor, Ltop, .5f), f * (M[10] * ao + gloss * .5f)));
  }
  if (M[4] > M[3]) { f8 t = cl((dist - M[3]) * (1 / (M[4] - M[3])), 0, 1); t = t * t * (3 - 2 * t); r = add(mul(r, 1 - t), mul(v(M[0], M[1], M[2]), t)); }
  *out = r;
}

// ---- points that are not eight in a row wait here until there are eight of the same block
static struct { float a[8], b[8], z[8], ao[8], c[8], s[8], w[8]; int at[8]; } WQ[MAXP + 1]; static u8 WN[MAXP + 1], WU[MAXP + 1]; static int USED[MAXP + 1], nUSED;
static float AR[BAND * MAXW], AG[BAND * MAXW], AB[BAND * MAXW]; static int GW, GH, BY0, PW;
I void shine(int at, float w, float r, float g, float b) { int gx = (at % PW) / 4, gy = (BY0 + at / PW) / 4; if (gx < GW && gy < GH) { float *t = GLOW + (gy * GW + gx) * 3; w *= .0625f; t[0] += r * w; t[1] += g * w; t[2] += b * w; } }
static void flush(int id) {
  int n = WN[id]; if (!n) return; WN[id] = 0; V8 c, g; shade(id, ld(WQ[id].a), ld(WQ[id].b), ld(WQ[id].z), ld(WQ[id].ao), ld(WQ[id].c), ld(WQ[id].s), &c, &g);
  for (int i = 0; i < n; i++) { int at = WQ[id].at[i]; float w = WQ[id].w[i]; AR[at] += c.x[i] * w; AG[at] += c.y[i] * w; AB[at] += c.z[i] * w; if (id < MAXP && G[id].emit > 0) shine(at, w, g.x[i], g.y[i], g.z[i]); }
}
I void later(int id, float a, float b, float z, float ao, float c, float s, float w, int at) {
  if (!WU[id]) { WU[id] = 1; USED[nUSED++] = id; } int n = WN[id]; WQ[id].a[n] = a; WQ[id].b[n] = b; WQ[id].z[n] = z; WQ[id].ao[n] = ao; WQ[id].c[n] = c; WQ[id].s[n] = s; WQ[id].w[n] = w; WQ[id].at[n] = at; WN[id] = n + 1; if (n == 7) flush(id);
}

int limits(int what) { return what == 0 ? MAXW : what == 1 ? MAXH : MAXP; }
// P: the blocks, C: eye 3, looking at 3, angle, roll, shift 2. m: fog color 3, fog start, end, exposure, shadow center 3, shadow radius, rim light, size of the corner shadows, color strength, how dark the edges of the picture are
// out: W x H x 3 bytes. glow: W/4 x H/4 x 3 floats, what shines
int raster(const float *P, int n, const float *C, const float *L, int W, int H, const float *m, u8 *out, float *glow) {
  if (W > MAXW || H > MAXH || n > MAXP || W % 8 || H % BAND) return 1;
  static float RC[64], RS[64]; static int ready; if (!ready) { ready = 1;
    for (int k = 0; k < 64; k++) { float a = h3(k & 7, k >> 3, 9) * 6.2832f; RC[k] = cs(a); RS[k] = sn(a); } for (int i = 0; i < 10; i++) { float r = sq((i + .5f) / 10); BX[i] = cs(i * 2.39996f) * r; BY[i] = sn(i * 2.39996f) * r; }
    for (int i = 0; i <= 4096; i++) { float x = i / 1024.f; x *= x; x = x * (2.51f * x + .03f) / (x * (2.43f * x + .59f) + .14f); TM[i] = (u8)(pw(B(cl(x, 0, 1)), B(1 / 2.2f))[0] * 255 + .5f); } }
  M = m; for (int i = 0; i < n; i++) { const float *p = P + i * 25; Prim *g = G + i; g->type = (int)p[0]; g->mat = (int)p[1]; g->h = v(p[3], p[4], p[5]); g->X = v(p[6], p[9], p[12]); g->Y = v(p[7], p[10], p[13]); g->Z = v(p[8], p[11], p[14]); g->T = v(p[15], p[16], p[17]); g->col = v(p[18], p[19], p[20]); g->emit = p[21]; g->gloss = p[22]; g->bevel = p[23]; g->alpha = p[24]; if (g->type == 1) { g->rad = mn(g->h.x, mn(g->h.y, g->h.z)); g->h = v(g->rad, g->rad, g->rad); } }
  Lsd = norm(v(L[0], L[1], L[2])); Lsc = v(L[3], L[4], L[5]); Lsoft = L[6]; Ltop = v(L[7], L[8], L[9]); Lhor = v(L[10], L[11], L[12]); Lbot = v(L[13], L[14], L[15]); Ln = im((int)L[16], 8); for (int i = 0; i < Ln; i++) { const float *q = L + 17 + i * 7; Ld[i] = norm(v(q[0], q[1], q[2])); Lc[i] = v(q[3], q[4], q[5]); Ls[i] = q[6]; }
  K.o = v(C[0], C[1], C[2]); K.f = norm(v(C[3] - C[0], C[4] - C[1], C[5] - C[2])); K.r = norm(cross(K.f, v(0, 1, 0))); K.u = cross(K.r, K.f); { float s = sn(C[7]), q = cs(C[7]); V r = add(mul(K.r, q), mul(K.u, s)), u = sub(mul(K.u, q), mul(K.r, s)); K.r = r; K.u = u; } K.t = sn(C[6] * .5f) / cs(C[6] * .5f); K.as = (float)W / H; K.sx = C[8]; K.sy = C[9];
  int w = W * SS, h = H * SS, stride = w + 16, nb = H / BAND, ns = SN / STILE; K.w = w; K.h = h;
  sf = mul(Lsd, -1); sr = norm(ab(sf.y) < .9f ? cross(sf, v(0, 1, 0)) : cross(sf, v(1, 0, 0))); su = cross(sf, sr); so = v(m[6], m[7], m[8]); ssc = SN / (2 * m[9]);
  nVS = nVC = nPS = nPC = 0; for (int i = 0; i < n; i++) { BS[i] = BM[i] = NOWHERE; faces(i); }
  // what changed since the last picture? With the same camera and light only that is drawn again
  int same = n0 >= 0 && W == W0 && H == H0; for (int i = 0; i < 10; i++) same &= C[i] == C0[i]; for (int i = 0; i < 17 + Ln * 7; i++) same &= L[i] == L0[i]; for (int i = 0; i < 14; i++) same &= m[i] == M0[i];
  for (int b = 0; b < nb; b++) { PD.l[b] = same ? W : 0; PD.r[b] = same ? 0 : W; } for (int b = 0; b < ns; b++) { PM.l[b] = same ? SN : 0; PM.r[b] = same ? 0 : SN; } for (int i = 0; i <= ns * ns; i++) SD[i] = 0;
  if (same) for (int i = 0; i < ix(n, n0); i++) {
    if (i < n && i < n0) { int eq = 1; for (int j = 0; j < 25; j++) eq &= P[i * 25 + j] == R0[i * 25 + j]; if (eq) continue; }
    for (int o = 0; o < 2; o++) { if (i >= (o ? n0 : n)) continue; Box a = o ? BS0[i] : BS[i], c = o ? BM0[i] : BM[i]; int e = 3 + (int)mx(1.2f, Lsoft * ssc * 2.2f) + (int)(.06f * ssc);
      if (a.x1 > 0 && a.x0 < w) for (int b = ix(0, a.y0 / SS / BAND); b <= im(nb - 1, a.y1 / SS / BAND); b++) grow(&PD, b, ix(0, a.x0 / SS) & ~7, im(W, (a.x1 / SS + 8) & ~7));
      if (c.x1 > 0 && c.x0 < SN && c.y1 > 0) { for (int b = ix(0, c.y0 / STILE); b <= im(ns - 1, c.y1 / STILE); b++) grow(&PM, b, ix(0, c.x0), im(SN, c.x1 + 1)); for (int y = ix(0, (c.y0 - e) / STILE); y <= im(ns - 1, (c.y1 + e) / STILE); y++) for (int x = ix(0, (c.x0 - e) / STILE); x <= im(ns - 1, (c.x1 + e) / STILE); x++) SD[y * ns + x] = 1; } }
  }
  for (int y = 0; y < h; y++) { int b = y / (BAND * SS), l = PD.l[b] * SS, r = PD.r[b] * SS; if (l < r) { __builtin_memset(D + (u64)y * stride + l, 0, (u64)(r - l) * 4); __builtin_memset(ID + (u64)y * stride + l, 255, (u64)(r - l) * 2); } }
  for (int y = 0; y < SN; y++) for (int x = PM.l[y / STILE]; x < PM.r[y / STILE]; x++) SM[y * SN + x] = -1e9f;
  for (int i = 0; i < nPC; i++) fill(VC + PC[i].s, PC[i].n, h, stride, &PD, BAND * SS, SS, D, ID, PC[i].id);
  for (int i = 0; i < nPS; i++) fill(VS + PS[i].s, PS[i].n, SN, SN, &PM, STILE, 1, SM, 0, 0);
  PC_ = PD; corners(W, H, stride, m[11]);
  if (same) for (int y = 0; y < H / 2; y++) { const u16 *q = SI + y * AS; int a = 0, b = W / 8 - 1; while (a <= b && !SD[q[a]]) a++; if (a > b) continue; while (!SD[q[b]]) b--; grow(&PC_, y / 8, a * 8, b * 8 + 8); } // a shadow moved there
  n0 = n; W0 = W; H0 = H; for (int i = 0; i < 10; i++) C0[i] = C[i]; for (int i = 0; i < 17 + Ln * 7; i++) L0[i] = L[i]; for (int i = 0; i < 14; i++) M0[i] = m[i]; __builtin_memcpy(R0, P, (u64)n * 100); __builtin_memcpy(BS0, BS, (u64)n * sizeof(Box)); __builtin_memcpy(BM0, BM, (u64)n * sizeof(Box));
  GW = W / 4; GH = H / 4; PW = W;
  const f8 sat = B(m[12]); const float ex = m[5]; const float kx = 2.f / W * K.t * K.as, x0 = (-1 - K.sx) * K.t * K.as, ky = -2.f / H * K.t, yt = (1 - K.sy) * K.t;
  for (int y0 = 0; y0 < H; y0 += BAND) {
    int nr = BAND, xl = PC_.l[y0 / BAND], xr = PC_.r[y0 / BAND]; if (xl >= xr) continue; BY0 = y0; __builtin_memset(AR, 0, (u64)nr * W * 4); __builtin_memset(AG, 0, (u64)nr * W * 4); __builtin_memset(AB, 0, (u64)nr * W * 4); for (int y = y0 / 4; y < (y0 + nr) / 4; y++) __builtin_memset(GLOW + (y * GW + xl / 4) * 3, 0, (u64)(xr - xl) / 4 * 12);
    for (int y = y0; y < y0 + nr; y++) {
      const float *d0 = D + (u64)(y * SS) * stride, *d1 = d0 + stride; const u16 *i0 = ID + (u64)(y * SS) * stride, *i1 = i0 + stride; int ay = y / 2, ay2 = im(ix(ay + (y & 1 ? 1 : -1), 0), H / 2 - 1); const f8 cc = ld(RC + (y & 7) * 8), ss = ld(RS + (y & 7) * 8), by = B(yt + ky * (y + .5f));
      for (int x = xl; x < xr; x += 8) {
        f8 a = ld(d0 + 2 * x), b = ld(d0 + 2 * x + 8), c = ld(d1 + 2 * x), e = ld(d1 + 2 * x + 8), s[4] = {__builtin_shufflevector(a, b, 0, 2, 4, 6, 8, 10, 12, 14), __builtin_shufflevector(a, b, 1, 3, 5, 7, 9, 11, 13, 15), __builtin_shufflevector(c, e, 0, 2, 4, 6, 8, 10, 12, 14), __builtin_shufflevector(c, e, 1, 3, 5, 7, 9, 11, 13, 15)};
        h16 p, q; __builtin_memcpy(&p, i0 + 2 * x, 32); __builtin_memcpy(&q, i1 + 2 * x, 32); u16 id = i0[2 * x]; int one = __builtin_reduce_or((p ^ id) | (q ^ id)) == 0; int at = (y - y0) * W + x;
        f8 lim = s[0] * .004f; i8 close = (ab(s[1] - s[0]) <= lim) & (ab(s[2] - s[0]) <= lim) & (ab(s[3] - s[0]) <= lim); f8 ao = B(1.f), ax = x0 + kx * (LANE + (float)x + .5f);
        if (!one || id != 0xffff) { f8 t = B(0.f), u = t, l2 = s[0] * .02f; for (int j = 0; j < 2; j++) { int o = (j ? ay2 : ay) * AS + x / 2 - 1; f8 z = ld(HZ + o), k = ld(AO2 + o); for (int i = 0; i < 2; i++) { f8 zz = i ? __builtin_shufflevector(z, z, 0, 2, 1, 3, 2, 4, 3, 5) : __builtin_shufflevector(z, z, 1, 1, 2, 2, 3, 3, 4, 4), kk = i ? __builtin_shufflevector(k, k, 0, 2, 1, 3, 2, 4, 3, 5) : __builtin_shufflevector(k, k, 1, 1, 2, 2, 3, 3, 4, 4), wt = sel(ab(zz - s[0]) < l2, B(1.f), B(.01f)); t += kk * wt; u += wt; } } ao = t / u; }
        if (one && all(close)) { V8 r, g; int k = id == 0xffff ? MAXP : id; shade(k, ax, by, .25f * (s[0] + s[1] + s[2] + s[3]), ao, cc, ss, &r, &g); st(AR + at, r.x); st(AG + at, r.y); st(AB + at, r.z); if (k < MAXP && G[k].emit > 0) for (int i = 0; i < 8; i++) shine(at + i, 1, g.x[i], g.y[i], g.z[i]); continue; }
        for (int i = 0; i < 8; i++) { // looks at the same block in this pixel are put together
          float gz[4], gx[4], gy[4]; int gi[4], gn[4], ng = 0; u16 ids[4] = {i0[2 * (x + i)], i0[2 * (x + i) + 1], i1[2 * (x + i)], i1[2 * (x + i) + 1]};
          for (int j = 0; j < 4; j++) { float z = s[j][i], dx = j & 1 ? .25f : -.25f, dy = j & 2 ? .25f : -.25f; int k = 0; for (; k < ng; k++) if (gi[k] == ids[j] && ab(gz[k] / gn[k] - z) <= z * .004f) break; if (k == ng) { gi[k] = ids[j]; gz[k] = gx[k] = gy[k] = 0; gn[k] = 0; ng++; } gz[k] += z; gx[k] += dx; gy[k] += dy; gn[k]++; }
          for (int k = 0; k < ng; k++) { float o = 1.f / gn[k]; later(gi[k] == 0xffff ? MAXP : gi[k], ax[i] + kx * gx[k] * o, by[i] + ky * gy[k] * o, gz[k] * o, s[0][i] > 0 ? ao[i] : 1.f, cc[i], ss[i], gn[k] * .25f, at + i); }
        }
      }
    }
    for (int i = 0; i < nUSED; i++) { flush(USED[i]); WU[USED[i]] = 0; } nUSED = 0;
    for (int y = 0; y < nr; y++) for (int i = y * W + xl; i < y * W + xr; i += 8) {
      f8 dx = (LANE + (float)(i % W)) * (1.f / W) - .5f, vg; float dy = (float)(y0 + i / W) / H - .5f; vg = 1 - mn((dx * dx * 1.2f + dy * dy * 1.4f) * 1.6f, B(1.f)) * m[13]; vg *= vg * ex; f8 r = ld(AR + i) * vg, g = ld(AG + i) * vg, b = ld(AB + i) * vg, l = .3f * r + .59f * g + .11f * b; r = l + (r - l) * sat; g = l + (g - l) * sat; b = l + (b - l) * sat; i8 p[3] = {ci(mn(sq(mx(r, B(0.f))) * 1024, B(4096.f))), ci(mn(sq(mx(g, B(0.f))) * 1024, B(4096.f))), ci(mn(sq(mx(b, B(0.f))) * 1024, B(4096.f)))};
      u8 *o = OUT + ((u64)y0 * W + i) * 3; for (int j = 0; j < 8; j++, o += 3) { o[0] = TM[p[0][j]]; o[1] = TM[p[1][j]]; o[2] = TM[p[2][j]]; }
    }
  }
  __builtin_memcpy(out, OUT, (u64)W * H * 3); if (glow) __builtin_memcpy(glow, GLOW, (u64)GW * GH * 12); return 0;
}
// how far away each fourth pixel of the last picture is (0 = sky), W/4 x H/4
void zbuf(int W, int H, float *out) { int stride = W * SS + 16; for (int y = 0; y < H / 4; y++) for (int x = 0; x < W / 4; x++) { float i = D[(u64)((y * 4 + 2) * SS) * stride + (x * 4 + 2) * SS]; out[y * (W / 4) + x] = i > 0 ? 1 / i : 0; } }
// puts a sticker (its colors already times its see-through) on the picture. a: 0..256
void paste(u8 *img, int W, int H, const u8 *sp, int w, int h, int x0, int y0, int a) {
  int xa = ix(0, -x0), xb = im(w, W - x0); for (int y = ix(0, -y0); y < im(h, H - y0); y++) { u8 *d = img + ((u64)(y + y0) * W + x0 + xa) * 3; const u8 *s = sp + ((u64)y * w + xa) * 4;
    for (int x = xa; x < xb; x++, d += 3, s += 4) { int al = s[3] * a; if (!al) continue; int k = 65280 - al; for (int c = 0; c < 3; c++) d[c] = (u8)((s[c] * a * 255 + d[c] * k + 32640) / 65280); } }
}
// from red, green, blue to what videos use (BT.709)
void yuv(const u8 *in, int W, int H, u8 *out) {
  u8 *Y = out, *U = out + W * H, *Q = U + W * H / 4;
  for (int y = 0; y < H; y++) { const u8 *p = in + (u64)y * W * 3; u8 *o = Y + (u64)y * W; for (int x = 0; x < W; x++) o[x] = (u8)((p[3 * x] * 11966 + p[3 * x + 1] * 40254 + p[3 * x + 2] * 4064 + (16 << 16) + 32768) >> 16); }
  for (int y = 0; y < H / 2; y++) { const u8 *p = in + (u64)(2 * y) * W * 3, *q = p + W * 3; u8 *u = U + (u64)y * (W / 2), *t = Q + (u64)y * (W / 2); for (int x = 0; x < W / 2; x++) { int i = 6 * x, r = p[i] + p[i + 3] + q[i] + q[i + 3], g = p[i + 1] + p[i + 4] + q[i + 1] + q[i + 4], b = p[i + 2] + p[i + 5] + q[i + 2] + q[i + 5]; u[x] = (u8)((-r * 6596 - g * 22189 + b * 28784 + (128 << 18) + 131072) >> 18); t[x] = (u8)((r * 28784 - g * 26145 - b * 2639 + (128 << 18) + 131072) >> 18); } }
}
// a sound through k filters, one after the other. f: b0 b1 b2 a1 a2 of each
void filters(double *x, int n, const double *f, int k) { for (; k--; f += 5) { double b0 = f[0], b1 = f[1], b2 = f[2], a1 = f[3], a2 = f[4], p = 0, q = 0; for (int i = 0; i < n; i++) { double v = x[i], y = b0 * v + p; p = b1 * v - a1 * y + q; q = b2 * v - a2 * y; x[i] = y; } } }
// a plucked string: what comes out goes back in, p samples later
void string(double *x, int n, int p, double g) { for (int i = p; i < n; i++) x[i] += g * (x[i - p] + (i > p ? x[i - p - 1] : 0)); }
// adds light to a picture
void lighten(u8 *img, const u8 *a, int n) { for (int i = 0; i < n; i++) { int v = (255 - img[i]) * (255 - a[i]) + 128; img[i] = (u8)(255 - ((v + (v >> 8)) >> 8)); } }

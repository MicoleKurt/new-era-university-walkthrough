/**
 * Scales a finished picture up to the screen along its edges instead of across them.
 * After EASU of AMD FidelityFX Super Resolution 1.0, Copyright (c) 2021 Advanced Micro Devices, Inc., MIT licence.
 * Needs `uniform sampler2D tPicture` and `uniform vec2 uFrom` (size of the picture in pixels).
 */
export const UPSCALE = /* glsl */ `
vec3 pixel( ivec2 p ) { return texelFetch( tPicture, clamp( p, ivec2( 0 ), ivec2( uFrom ) - 1 ), 0 ).rgb; }
float light( vec3 c ) { return c.g + 0.5 * ( c.r + c.b ); }

void turn( inout vec2 dir, inout float len, float w, float a, float b, float c, float d, float e ) {
  float x = d - b;
  float y = e - a;
  dir += vec2( x, y ) * w;
  float lx = clamp( abs( x ) / max( max( abs( d - c ), abs( c - b ) ), 1e-5 ), 0.0, 1.0 );
  float ly = clamp( abs( y ) / max( max( abs( e - c ), abs( c - a ) ), 1e-5 ), 0.0, 1.0 );
  len += ( lx * lx + ly * ly ) * w;
}

void tap( inout vec3 sum, inout float weight, vec2 off, vec2 dir, vec2 len, float lob, float clip, vec3 c ) {
  vec2 v = vec2( dot( off, dir ), dot( off, vec2( -dir.y, dir.x ) ) ) * len;
  float d2 = min( dot( v, v ), clip );
  float wb = 0.4 * d2 - 1.0;
  float wa = lob * d2 - 1.0;
  float w = ( 1.5625 * wb * wb - 0.5625 ) * wa * wa;
  sum += c * w;
  weight += w;
}

vec3 upscale( vec2 uv ) {
  vec2 at = uv * uFrom - 0.5;
  ivec2 o = ivec2( floor( at ) );
  vec2 p = at - vec2( o );
  vec3 b = pixel( o + ivec2( 0, -1 ) ), c = pixel( o + ivec2( 1, -1 ) );
  vec3 e = pixel( o + ivec2( -1, 0 ) ), f = pixel( o ), g = pixel( o + ivec2( 1, 0 ) ), h = pixel( o + ivec2( 2, 0 ) );
  vec3 i = pixel( o + ivec2( -1, 1 ) ), j = pixel( o + ivec2( 0, 1 ) ), k = pixel( o + ivec2( 1, 1 ) ), l = pixel( o + ivec2( 2, 1 ) );
  vec3 n = pixel( o + ivec2( 0, 2 ) ), q = pixel( o + ivec2( 1, 2 ) );
  float lf = light( f ), lg = light( g ), lj = light( j ), lk = light( k );
  vec2 dir = vec2( 0.0 );
  float len = 0.0;
  turn( dir, len, ( 1.0 - p.x ) * ( 1.0 - p.y ), light( b ), light( e ), lf, lg, lj );
  turn( dir, len, p.x * ( 1.0 - p.y ), light( c ), lf, lg, light( h ), lk );
  turn( dir, len, ( 1.0 - p.x ) * p.y, lf, light( i ), lj, lk, light( n ) );
  turn( dir, len, p.x * p.y, lg, lj, lk, light( l ), light( q ) );
  float size = dot( dir, dir );
  dir = size < 1.0 / 32768.0 ? vec2( 1.0, 0.0 ) : dir * inversesqrt( size );
  len = 0.25 * len * len;
  float stretch = 1.0 / max( abs( dir.x ), abs( dir.y ) );
  vec2 shape = vec2( 1.0 + ( stretch - 1.0 ) * len, 1.0 - 0.5 * len );
  float lob = 0.5 - 0.29 * len;
  float clip = 1.0 / lob;
  vec3 sum = vec3( 0.0 );
  float weight = 0.0;
  tap( sum, weight, vec2( 0.0, -1.0 ) - p, dir, shape, lob, clip, b );
  tap( sum, weight, vec2( 1.0, -1.0 ) - p, dir, shape, lob, clip, c );
  tap( sum, weight, vec2( -1.0, 0.0 ) - p, dir, shape, lob, clip, e );
  tap( sum, weight, -p, dir, shape, lob, clip, f );
  tap( sum, weight, vec2( 1.0, 0.0 ) - p, dir, shape, lob, clip, g );
  tap( sum, weight, vec2( 2.0, 0.0 ) - p, dir, shape, lob, clip, h );
  tap( sum, weight, vec2( -1.0, 1.0 ) - p, dir, shape, lob, clip, i );
  tap( sum, weight, vec2( 0.0, 1.0 ) - p, dir, shape, lob, clip, j );
  tap( sum, weight, vec2( 1.0, 1.0 ) - p, dir, shape, lob, clip, k );
  tap( sum, weight, vec2( 2.0, 1.0 ) - p, dir, shape, lob, clip, l );
  tap( sum, weight, vec2( 0.0, 2.0 ) - p, dir, shape, lob, clip, n );
  tap( sum, weight, vec2( 1.0, 2.0 ) - p, dir, shape, lob, clip, q );
  return clamp( sum / weight, min( min( f, g ), min( j, k ) ), max( max( f, g ), max( j, k ) ) );
}`;

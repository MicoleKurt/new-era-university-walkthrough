import { ShaderChunk } from 'three';

/*
 * The sun is a disc, and thin cloud makes it wider. So the edge of a shadow is sharp at the foot of a post and soft where a roof ten metres up
 * casts it. The shadow map cannot say how high the caster stands, but it can answer whether something in the way stands higher than a given
 * height: a few reads against raised depths find out how much of what is around stands high, and the others draw an edge of that width.
 */

/** Length along the light that the shadow camera covers, in metres. Same as near and far in environment.ts. */
export const SHADOW_NEAR = 1;
export const SHADOW_FAR = 420;

const PLAIN = `shadow = (
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 0, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 1, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 2, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 3, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 4, 5, phi ) * radius, shadowCoord.z ) )
				) * 0.2;`;

const SOFT = /* glsl */ `
				// The whole part of shadowIntensity counts frames. The reads turn with it, and the gathered picture of render/temporal.ts smooths their dots away.
				phi += floor( shadowIntensity - 1.0 ) * 2.399963;
				shadowIntensity = 1.0;
				// shadowRadius holds the widening in texels for every metre between the caster and the ground.
				float metre = 1.0 / ${(SHADOW_FAR - SHADOW_NEAR).toFixed(1)};
				vec2 wide = texelSize * clamp( shadowRadius * 14.0, 1.5, 7.0 );
				// The large map of the high level gets two heights and more reads. Elsewhere three reads for one height have to do.
				bool rich = shadowMapSize.x > 3000.0;
				float high = 0.0;
				for ( int i = 0; i < 4; i ++ ) {
					if ( i == 3 && ! rich ) break;
					vec3 at = vec3( shadowCoord.xy + vogelDiskSample( i, 4, phi ) * wide, shadowCoord.z );
					high += 1.0 - texture( shadowMap, at - vec3( 0.0, 0.0, 4.0 * metre ) );
					if ( rich ) high += 1.0 - texture( shadowMap, at - vec3( 0.0, 0.0, 11.0 * metre ) );
				}
				radius = texelSize * clamp( shadowRadius * ( 1.0 + high * ( rich ? 1.75 : 3.0 ) ), rich ? 1.6 : 1.0, 7.0 ); // less, and the edge of a thin ledge shows the steps of the map
				int reads = rich ? 8 : 5;
				shadow = 0.0;
				for ( int i = 0; i < 8; i ++ ) {
					if ( i == reads ) break;
					shadow += texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( i, reads, phi ) * radius, shadowCoord.z ) );
				}
				shadow /= float( reads );`;

const squeeze = (s: string): string => s.replace(/\s+/g, ' ');

/** Finds the block whatever its white space looks like. */
function swap(chunk: string, from: string, to: string): string {
  const start = squeeze(from).split(' ')[0];
  for (let i = chunk.indexOf(start); i >= 0; i = chunk.indexOf(start, i + 1)) {
    for (let j = i + from.length - 200; j < Math.min(chunk.length, i + from.length + 200); j++) {
      if (chunk[j] === ';' && squeeze(chunk.slice(i, j + 1)) === squeeze(from)) return chunk.slice(0, i) + to + chunk.slice(j + 1);
    }
  }
  throw new Error('three.js draws shadows in another way now, see soft-shadows.ts');
}

ShaderChunk.shadowmap_pars_fragment = swap(ShaderChunk.shadowmap_pars_fragment, PLAIN, SOFT);

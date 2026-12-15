import { Config } from '@remotion/cli/config';

const gl = (process.env.REMOTION_GL || (process.platform === 'linux' ? 'swangle' : 'angle')) as
  | 'angle'
  | 'swangle'
  | 'swiftshader'
  | 'egl'
  | 'vulkan'
  | 'angle-egl';

Config.setChromiumOpenGlRenderer(gl);
if (process.env.REMOTION_BROWSER) {
  Config.setBrowserExecutable(process.env.REMOTION_BROWSER);
}

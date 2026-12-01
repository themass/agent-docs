// The planeduel theme. `astryx experimental theme editor` wrote this file once and never changes it again.
// The checked settings live in planeduel.settings.json and the generated planeduel.settings.ts;
// change them with `astryx experimental theme editor set planeduel ...`. Add your own changes below: they win over the settings.
import {defineTheme} from '@astryxdesign/core/theme';
import {planeduelSettings} from './planeduel.settings';

export const planeduelTheme = defineTheme({
  extends: planeduelSettings,
  name: 'planeduel',
});

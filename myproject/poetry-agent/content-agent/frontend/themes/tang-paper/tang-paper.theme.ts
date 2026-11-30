// The tang-paper theme. `astryx experimental theme editor` wrote this file once and never changes it again.
// The checked settings live in tang-paper.settings.json and the generated tang-paper.settings.ts;
// change them with `astryx experimental theme editor set tang-paper ...`. Add your own changes below: they win over the settings.
import {defineTheme} from '@astryxdesign/core/theme';
import {tangPaperSettings} from './tang-paper.settings';

export const tangPaperTheme = defineTheme({
  extends: tangPaperSettings,
  name: 'tang-paper',
});

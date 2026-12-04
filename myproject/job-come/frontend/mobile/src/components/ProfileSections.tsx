import { Ionicons } from '@expo/vector-icons';
import { StyleSheet, Text, View } from 'react-native';
import type { ProfilePayload } from '../api/profileApi';
import { useI18n, type Translate } from '../i18n';
import { theme } from '../theme';

/**
 * The full read-only view of one profile: every section the server confirmed, not just the
 * contact line. The 简历 tab is where a user checks "did the upload capture my career", and a
 * card that only shows name/email/3 counts reads as an empty profile even when the parse worked.
 *
 * Sections with no data are skipped entirely — an empty "工作经历" heading underlines doubt
 * rather than answering it. `confidence` marks (needs_review / inferred) stay visible: an
 * unconfirmed line is a question the user should see, not something to hide until it is fixed.
 */
export function ProfileDetailSections({ payload }: { payload: ProfilePayload }) {
  const { t } = useI18n();
  const contact = payload.contact;
  type ContactRow = { icon: keyof typeof Ionicons.glyphMap; text: string };
  const contactRows: ContactRow[] = [
    contact.phone ? { icon: 'call-outline', text: contact.phone } : null,
    contact.location ? { icon: 'location-outline', text: contact.location } : null,
    ...(contact.links ?? []).map((link) => ({ icon: 'link-outline', text: link.url })),
  ].filter((row): row is ContactRow => row !== null);

  const experiences = payload.experiences ?? [];
  const projects = payload.projects ?? [];
  const education = payload.education ?? [];
  const skills = payload.skills ?? [];

  const hasAny = contactRows.length > 0 || !!payload.summary || experiences.length > 0 || projects.length > 0 || education.length > 0 || skills.length > 0;
  if (!hasAny) return null;

  return (
    <View style={styles.stack}>
      {contactRows.length > 0 ? (
        <Section title={t('profileSections.contact')} icon="id-card-outline">
          {contactRows.map((row) => (
            <View key={`${row.icon}:${row.text}`} style={styles.contactRow}>
              <Ionicons name={row.icon} size={15} color={theme.colors.muted} />
              <Text style={styles.contactText}>{row.text}</Text>
            </View>
          ))}
        </Section>
      ) : null}

      {payload.summary ? (
        <Section title={t('profileSections.summary')} icon="text-outline">
          <Text style={styles.summaryText}>{payload.summary}</Text>
        </Section>
      ) : null}

      {experiences.length > 0 ? (
        <Section title={t('profileSections.experience', { count: experiences.length })} icon="briefcase-outline">
          {experiences.map((item, index) => (
            <View key={item.id || `exp-${index}`} style={styles.item}>
              <View style={styles.itemHead}>
                <Text style={styles.itemTitle}>{item.company}</Text>
                <ConfidenceBadge confidence={item.confidence} />
              </View>
              <Text style={styles.itemRole}>{[item.title, item.location].filter(Boolean).join(' · ')}</Text>
              <Text style={styles.itemDates}>{dateRange(item.start_date, item.end_date, t)}</Text>
              {item.scope ? <Text style={styles.itemBody}>{item.scope}</Text> : null}
              {(item.highlights ?? []).map((line, i) => (
                <Text key={i} style={styles.bullet}>· {line}</Text>
              ))}
              {(item.skills ?? []).length > 0 ? <SkillRow skills={item.skills ?? []} /> : null}
            </View>
          ))}
        </Section>
      ) : null}

      {projects.length > 0 ? (
        <Section title={t('profileSections.projects', { count: projects.length })} icon="construct-outline">
          {projects.map((item, index) => (
            <View key={item.id || `proj-${index}`} style={styles.item}>
              <View style={styles.itemHead}>
                <Text style={styles.itemTitle}>{item.name}</Text>
                <ConfidenceBadge confidence={item.confidence} />
              </View>
              {item.role ? <Text style={styles.itemRole}>{item.role}</Text> : null}
              {item.start_date || item.end_date ? <Text style={styles.itemDates}>{dateRange(item.start_date, item.end_date, t)}</Text> : null}
              {item.description ? <Text style={styles.itemBody}>{item.description}</Text> : null}
              {(item.highlights ?? []).map((line, i) => (
                <Text key={i} style={styles.bullet}>· {line}</Text>
              ))}
            </View>
          ))}
        </Section>
      ) : null}

      {education.length > 0 ? (
        <Section title={t('profileSections.education', { count: education.length })} icon="school-outline">
          {education.map((item, index) => (
            <View key={item.id || `edu-${index}`} style={styles.item}>
              <View style={styles.itemHead}>
                <Text style={styles.itemTitle}>{item.school}</Text>
                <ConfidenceBadge confidence={item.confidence} />
              </View>
              <Text style={styles.itemRole}>{[item.degree, item.major].filter(Boolean).join(' · ')}</Text>
              {item.start_date || item.end_date ? <Text style={styles.itemDates}>{dateRange(item.start_date, item.end_date, t)}</Text> : null}
            </View>
          ))}
        </Section>
      ) : null}

      {skills.length > 0 ? (
        <Section title={t('profileSections.skills', { count: skills.length })} icon="flash-outline">
          <SkillRow skills={skills.map((skill) => (skill.level ? t('profileSections.skillWithLevel', { name: skill.name, level: skill.level }) : skill.name))} />
        </Section>
      ) : null}
    </View>
  );
}

function Section({ title, icon, children }: { title: string; icon: keyof typeof Ionicons.glyphMap; children: React.ReactNode }) {
  return (
    <View style={styles.card}>
      <View style={styles.sectionHead}>
        <Ionicons name={icon} size={16} color={theme.colors.primary} />
        <Text style={styles.sectionTitle}>{title}</Text>
      </View>
      {children}
    </View>
  );
}

function SkillRow({ skills }: { skills: string[] }) {
  return (
    <View style={styles.skillWrap}>
      {skills.map((skill, i) => (
        <Text key={`${skill}-${i}`} style={styles.skillPill}>{skill}</Text>
      ))}
    </View>
  );
}

/** A fact the parser could not confirm. Kept visible on purpose: these are the lines the
 * 简历教练 will ask about, and a resume exported with an unconfirmed claim is the user's risk. */
function ConfidenceBadge({ confidence }: { confidence?: string }) {
  const { t } = useI18n();
  if (confidence === 'confirmed' || !confidence) return null;
  const label = confidence === 'needs_review' ? t('profileSections.confidenceNeedsReview') : confidence === 'inferred' ? t('profileSections.confidenceInferred') : confidence;
  return <View style={styles.badge}><Text style={styles.badgeText}>{label}</Text></View>;
}

/** Backend dates come back as YYYY-MM or YYYY-MM-DD; show the compact 2019.03 – 至今 form. */
function dateRange(start: string | null | undefined, end: string | null | undefined, t: Translate): string {
  const fmt = (value?: string | null) => {
    if (!value) return '';
    const match = /^(\d{4})[-/](\d{1,2})/.exec(value);
    if (match) return `${match[1]}.${match[2].padStart(2, '0')}`;
    return value.slice(0, 7);
  };
  const from = fmt(start);
  const to = end ? fmt(end) : t('profileSections.present');
  if (!from && !end) return '';
  if (!from) return to;
  return `${from} – ${to}`;
}

const styles = StyleSheet.create({
  stack: { gap: 10, marginTop: 12 },
  card: { backgroundColor: theme.colors.surface, borderWidth: 1, borderColor: theme.colors.border, borderRadius: 16, padding: 15 },
  sectionHead: { flexDirection: 'row', alignItems: 'center', gap: 7, marginBottom: 10 },
  sectionTitle: { color: theme.colors.ink, fontSize: 14, fontWeight: '700' },
  contactRow: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingVertical: 4 },
  contactText: { color: theme.colors.ink, fontSize: 13, flex: 1 },
  summaryText: { color: theme.colors.ink, fontSize: 13, lineHeight: 21 },
  item: { paddingVertical: 10, borderTopWidth: 1, borderTopColor: theme.colors.border },
  itemHead: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  itemTitle: { color: theme.colors.ink, fontSize: 14, fontWeight: '700', flexShrink: 1 },
  itemRole: { color: theme.colors.muted, fontSize: 12, marginTop: 3 },
  itemDates: { color: theme.colors.muted, fontSize: 11, marginTop: 2 },
  itemBody: { color: theme.colors.ink, fontSize: 12.5, lineHeight: 19, marginTop: 6 },
  bullet: { color: theme.colors.ink, fontSize: 12.5, lineHeight: 19, marginTop: 5 },
  skillWrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 8 },
  skillPill: { color: theme.colors.primary, backgroundColor: theme.colors.primarySoft, borderRadius: 9, paddingHorizontal: 9, paddingVertical: 4, fontSize: 11.5, fontWeight: '600', overflow: 'hidden' },
  badge: { backgroundColor: '#FFF4E5', borderRadius: 8, paddingHorizontal: 7, paddingVertical: 3 },
  badgeText: { color: theme.colors.warning, fontSize: 10, fontWeight: '700' },
});

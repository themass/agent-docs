import { Ionicons } from '@expo/vector-icons';
import { Button, TextInput } from 'react-native-paper';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import type { ProfilePayload } from '../api/profileApi';
import { useI18n } from '../i18n';
import { theme } from '../theme';

/**
 * The editing half of the 修改档案 screen: every payload section the user can change, with the
 * untouched ones (links, photo, evidence_answers, constraints, preferences, meta, i18n) never
 * rendered — they live in the draft object and travel back on save. A PATCH sends the whole
 * payload, so a field this file drops is a field the server deletes.
 */
export type PayloadPatch = (fn: (payload: ProfilePayload) => ProfilePayload) => void;

export function ContactFields({ payload, patch }: { payload: ProfilePayload; patch: PayloadPatch }) {
  const { t } = useI18n();
  const contact = payload.contact;
  const setContact = (key: 'name' | 'email' | 'phone' | 'location', value: string) =>
    patch((prev) => ({ ...prev, contact: { ...prev.contact, [key]: value.trim() || null } }));
  return (
    <Section title={t('editor.contactTitle')}>
      <Field label={t('editor.name')} value={contact.name ?? ''} onChangeText={(v) => setContact('name', v)} maxLength={128} />
      <Field label={t('editor.email')} value={contact.email ?? ''} onChangeText={(v) => setContact('email', v)} keyboardType="email-address" autoCapitalize="none" maxLength={254} />
      <Field label={t('editor.phone')} value={contact.phone ?? ''} onChangeText={(v) => setContact('phone', v)} keyboardType="phone-pad" maxLength={64} />
      <Field label={t('editor.location')} value={contact.location ?? ''} onChangeText={(v) => setContact('location', v)} maxLength={128} />
    </Section>
  );
}

export function SummaryField({ payload, patch }: { payload: ProfilePayload; patch: PayloadPatch }) {
  const { t } = useI18n();
  return (
    <Section title={t('editor.summaryTitle')}>
      <TextInput
        mode="outlined"
        multiline
        numberOfLines={5}
        style={[styles.textArea, styles.tall]}
        value={payload.summary ?? ''}
        onChangeText={(v) => patch((prev) => ({ ...prev, summary: v.trim() || null }))}
        placeholder={t('editor.summaryPlaceholder')}
      />
    </Section>
  );
}

export function ExperienceEditor({ payload, patch, onAdd }: { payload: ProfilePayload; patch: PayloadPatch; onAdd: () => void }) {
  const { t } = useI18n();
  const items = payload.experiences ?? [];
  const patchAt = (index: number, change: Partial<(typeof items)[number]>) =>
    patch((prev) => {
      const next = [...(prev.experiences ?? [])];
      next[index] = { ...next[index], ...change };
      return { ...prev, experiences: next };
    });
  const remove = (index: number) => patch((prev) => ({ ...prev, experiences: (prev.experiences ?? []).filter((_, i) => i !== index) }));
  return (
    <Section title={t('editor.experienceTitle', { count: items.length })} onAdd={onAdd}>
      {items.map((item, index) => (
        <EntryCard key={item.id} onRemove={() => remove(index)}>
          <Field label={t('editor.company')} value={item.company} onChangeText={(v) => patchAt(index, { company: v })} />
          <Field label={t('editor.jobTitle')} value={item.title} onChangeText={(v) => patchAt(index, { title: v })} />
          <View style={styles.rowFields}>
            <Field style={styles.half} label={t('editor.startDateExample')} value={item.start_date ?? ''} onChangeText={(v) => patchAt(index, { start_date: v.trim() })} />
            <Field style={styles.half} label={t('editor.endDateOpen')} value={item.end_date ?? ''} onChangeText={(v) => patchAt(index, { end_date: v.trim() || null })} />
          </View>
          <Field label={t('editor.place')} value={item.location ?? ''} onChangeText={(v) => patchAt(index, { location: v.trim() || null })} />
          <Field label={t('editor.scope')} value={item.scope ?? ''} onChangeText={(v) => patchAt(index, { scope: v })} multiline rows={2} />
          <Field label={t('editor.highlights')} value={(item.highlights ?? []).join('\n')} onChangeText={(v) => patchAt(index, { highlights: v.split('\n') })} multiline rows={4} />
        </EntryCard>
      ))}
    </Section>
  );
}

export function ProjectEditor({ payload, patch, onAdd }: { payload: ProfilePayload; patch: PayloadPatch; onAdd: () => void }) {
  const { t } = useI18n();
  const items = payload.projects ?? [];
  const patchAt = (index: number, change: Partial<(typeof items)[number]>) =>
    patch((prev) => {
      const next = [...(prev.projects ?? [])];
      next[index] = { ...next[index], ...change };
      return { ...prev, projects: next };
    });
  const remove = (index: number) => patch((prev) => ({ ...prev, projects: (prev.projects ?? []).filter((_, i) => i !== index) }));
  return (
    <Section title={t('editor.projectsTitle', { count: items.length })} onAdd={onAdd}>
      {items.map((item, index) => (
        <EntryCard key={item.id} onRemove={() => remove(index)}>
          <Field label={t('editor.projectName')} value={item.name} onChangeText={(v) => patchAt(index, { name: v })} />
          <Field label={t('editor.myRole')} value={item.role ?? ''} onChangeText={(v) => patchAt(index, { role: v.trim() || null })} />
          <View style={styles.rowFields}>
            <Field style={styles.half} label={t('editor.startDateExampleProject')} value={item.start_date ?? ''} onChangeText={(v) => patchAt(index, { start_date: v.trim() })} />
            <Field style={styles.half} label={t('editor.endDateOpen')} value={item.end_date ?? ''} onChangeText={(v) => patchAt(index, { end_date: v.trim() || null })} />
          </View>
          <Field label={t('editor.projectIntro')} value={item.description ?? ''} onChangeText={(v) => patchAt(index, { description: v })} multiline rows={2} />
          <Field label={t('editor.projectScope')} value={item.scope ?? ''} onChangeText={(v) => patchAt(index, { scope: v })} multiline rows={2} />
          <Field label={t('editor.projectHighlights')} value={(item.highlights ?? []).join('\n')} onChangeText={(v) => patchAt(index, { highlights: v.split('\n') })} multiline rows={4} />
        </EntryCard>
      ))}
    </Section>
  );
}

export function EducationEditor({ payload, patch, onAdd }: { payload: ProfilePayload; patch: PayloadPatch; onAdd: () => void }) {
  const { t } = useI18n();
  const items = payload.education ?? [];
  const patchAt = (index: number, change: Partial<(typeof items)[number]>) =>
    patch((prev) => {
      const next = [...(prev.education ?? [])];
      next[index] = { ...next[index], ...change };
      return { ...prev, education: next };
    });
  const remove = (index: number) => patch((prev) => ({ ...prev, education: (prev.education ?? []).filter((_, i) => i !== index) }));
  return (
    <Section title={t('editor.educationTitle', { count: items.length })} onAdd={onAdd}>
      {items.map((item, index) => (
        <EntryCard key={item.id} onRemove={() => remove(index)}>
          <Field label={t('editor.school')} value={item.school} onChangeText={(v) => patchAt(index, { school: v })} />
          <View style={styles.rowFields}>
            <Field style={styles.half} label={t('editor.degree')} value={item.degree ?? ''} onChangeText={(v) => patchAt(index, { degree: v.trim() || null })} />
            <Field style={styles.half} label={t('editor.major')} value={item.major ?? ''} onChangeText={(v) => patchAt(index, { major: v.trim() || null })} />
          </View>
          <View style={styles.rowFields}>
            <Field style={styles.half} label={t('editor.start')} value={item.start_date ?? ''} onChangeText={(v) => patchAt(index, { start_date: v.trim() })} />
            <Field style={styles.half} label={t('editor.end')} value={item.end_date ?? ''} onChangeText={(v) => patchAt(index, { end_date: v.trim() || null })} />
          </View>
        </EntryCard>
      ))}
    </Section>
  );
}

export function SkillEditor({ payload, patch, onAdd }: { payload: ProfilePayload; patch: PayloadPatch; onAdd: () => void }) {
  const { t } = useI18n();
  const items = payload.skills ?? [];
  const patchAt = (index: number, change: Partial<(typeof items)[number]>) =>
    patch((prev) => {
      const next = [...(prev.skills ?? [])];
      next[index] = { ...next[index], ...change };
      return { ...prev, skills: next };
    });
  const remove = (index: number) => patch((prev) => ({ ...prev, skills: (prev.skills ?? []).filter((_, i) => i !== index) }));
  return (
    <Section title={t('editor.skillsTitle', { count: items.length })} onAdd={onAdd}>
      {items.map((item, index) => (
        <View key={`${item.name}-${index}`} style={styles.skillRow}>
          <Field style={styles.skillName} label={t('editor.skill')} value={item.name} onChangeText={(v) => patchAt(index, { name: v })} />
          <Field style={styles.skillLevel} label={t('editor.level')} value={item.level ?? ''} onChangeText={(v) => patchAt(index, { level: v.trim() || null })} />
          <Pressable accessibilityRole="button" onPress={() => remove(index)} hitSlop={10} style={styles.remove}>
            <Ionicons name="trash-outline" size={18} color={theme.colors.muted} />
          </Pressable>
        </View>
      ))}
    </Section>
  );
}

function Section({ title, onAdd, children }: { title: string; onAdd?: () => void; children: React.ReactNode }) {
  const { t } = useI18n();
  return (
    <View style={styles.section}>
      <View style={styles.sectionHead}>
        <Text style={styles.sectionTitle}>{title}</Text>
        {onAdd ? <Button mode="text" compact labelStyle={styles.addLabel} onPress={onAdd}>{t('editor.add')}</Button> : null}
      </View>
      {children}
    </View>
  );
}

function EntryCard({ onRemove, children }: { onRemove: () => void; children: React.ReactNode }) {
  return (
    <View style={styles.card}>
      <Pressable accessibilityRole="button" onPress={onRemove} hitSlop={10} style={styles.removeCorner}>
        <Ionicons name="trash-outline" size={18} color={theme.colors.muted} />
      </Pressable>
      {children}
    </View>
  );
}

export function Field({ label, value, onChangeText, multiline, rows, style, ...rest }: {
  label: string; value: string; onChangeText: (v: string) => void; multiline?: boolean; rows?: number; style?: object;
} & Omit<React.ComponentProps<typeof TextInput>, 'label' | 'multiline'>) {
  return (
    <View style={[styles.field, style]}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <TextInput
        mode="outlined"
        style={[styles.input, multiline && styles.textArea, multiline && rows ? { minHeight: rows * 24 + 12 } : null]}
        value={value}
        onChangeText={onChangeText}
        multiline={multiline}
        {...rest}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  section: { marginTop: 18 },
  sectionHead: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 },
  sectionTitle: { color: theme.colors.ink, fontSize: 14, fontWeight: '700' },
  addLabel: { color: theme.colors.primary, fontSize: 12, fontWeight: '700' },
  card: { borderWidth: 1, borderColor: theme.colors.border, borderRadius: 14, backgroundColor: theme.colors.surface, padding: 13, marginBottom: 10, marginTop: 4 },
  removeCorner: { position: 'absolute', top: 10, right: 10, zIndex: 1 },
  field: { marginBottom: 10 },
  fieldLabel: { color: theme.colors.muted, fontSize: 11, fontWeight: '600', marginBottom: 4 },
  input: { backgroundColor: theme.colors.surface, fontSize: 14 },
  textArea: { minHeight: 60 },
  tall: { minHeight: 120 },
  rowFields: { flexDirection: 'row', gap: 10 },
  half: { flex: 1 },
  skillRow: { flexDirection: 'row', alignItems: 'flex-end', gap: 8, marginBottom: 10 },
  skillName: { flex: 2 },
  skillLevel: { flex: 1 },
  remove: { padding: 6, marginBottom: 8 },
});

import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import { API_URL } from './api';
import { usePalette } from './theme';

const cuisine = { key: 'cuisine', label: 'Cuisine', maxLength: 100 };

const KINDS = [
  {
    key: 'recipe',
    label: 'Recipe',
    fields: [
      { key: 'name', label: 'Recipe name', maxLength: 100 },
      { key: 'dish', label: 'Dish', maxLength: 100 },
      cuisine,
      { key: 'ingredients', label: 'Ingredients', maxLength: 5000, multiline: true },
      { key: 'instructions', label: 'Instructions', maxLength: 10000, multiline: true },
    ],
  },
  { key: 'dish', label: 'Dish', fields: [{ key: 'name', label: 'Dish name', maxLength: 100 }, cuisine] },
  {
    key: 'restaurant',
    label: 'Restaurant',
    fields: [
      { key: 'name', label: 'Restaurant name', maxLength: 100 },
      cuisine,
      { key: 'location', label: 'Location', maxLength: 200 },
    ],
  },
];

export default function SubmitForm() {
  const c = usePalette();
  const [kind, setKind] = useState(KINDS[0]);
  const [values, setValues] = useState({});
  const [errors, setErrors] = useState({});
  const [notice, setNotice] = useState(null);
  const [sending, setSending] = useState(false);

  const chooseKind = next => {
    setKind(next);
    setErrors({});
    setNotice(null);
  };

  const change = (key, text) => {
    setValues(v => ({ ...v, [key]: text }));
    setErrors(e => ({ ...e, [key]: undefined }));
    setNotice(null);
  };

  const submit = async () => {
    const body = { kind: kind.key };
    const missing = {};
    for (const { key, label } of kind.fields) {
      body[key] = (values[key] ?? '').trim();
      if (!body[key]) missing[key] = 'This field is required.';
    }
    setErrors(missing);
    setNotice(null);
    if (Object.keys(missing).length) {
      setNotice({ error: true, text: 'Fill in the missing fields and try again.' });
      return;
    }

    setSending(true);
    try {
      const response = await fetch(`${API_URL}/submissions/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (response.ok) {
        setValues({});
        setNotice({ text: `Thanks! Your ${kind.key} was sent for review.` });
      } else if (response.status === 400) {
        const problems = await response.json();
        setErrors(Object.fromEntries(Object.entries(problems).map(([k, v]) => [k, [v].flat().join(' ')])));
        setNotice({ error: true, text: 'Some fields need fixing.' });
      } else if (response.status === 429) {
        setNotice({ error: true, text: 'Too many submissions for now. Try again later.' });
      } else {
        throw new Error(`HTTP ${response.status}`);
      }
    } catch (error) {
      console.warn('Could not submit:', error.message);
      setNotice({ error: true, text: "Couldn't send it. Check your connection and try again." });
    } finally {
      setSending(false);
    }
  };

  return (
    <ScrollView
      contentContainerStyle={styles.form}
      automaticallyAdjustKeyboardInsets
      keyboardShouldPersistTaps="handled"
      keyboardDismissMode="interactive"
    >
      <View accessibilityRole="radiogroup" style={[styles.kinds, { borderColor: c.line, backgroundColor: c.card }]}>
        {KINDS.map(k => {
          const active = k.key === kind.key;
          return (
            <Pressable
              key={k.key}
              testID={`kind-${k.key}`}
              accessibilityRole="radio"
              accessibilityState={{ checked: active, disabled: sending }}
              disabled={sending}
              onPress={() => chooseKind(k)}
              style={[styles.kind, active && { backgroundColor: c.accent }]}
            >
              <Text style={[styles.kindLabel, { color: active ? c.onAccent : c.text }]}>{k.label}</Text>
            </Pressable>
          );
        })}
      </View>

      {kind.fields.map(({ key, label, multiline, maxLength }) => (
        <View key={key}>
          <Text style={[styles.label, { color: c.text }]}>{label}</Text>
          <TextInput
            testID={`field-${key}`}
            accessibilityLabel={label}
            value={values[key] ?? ''}
            onChangeText={text => change(key, text)}
            editable={!sending}
            multiline={multiline}
            maxLength={maxLength}
            style={[
              styles.input,
              multiline && styles.multiline,
              { color: c.text, backgroundColor: c.card, borderColor: errors[key] ? c.error : c.line },
            ]}
          />
          {errors[key] ? <Text style={[styles.error, { color: c.error }]}>{errors[key]}</Text> : null}
        </View>
      ))}

      {notice ? (
        <Text accessibilityLiveRegion="polite" style={[styles.notice, { color: notice.error ? c.error : c.accent }]}>
          {notice.text}
        </Text>
      ) : null}

      <Pressable
        testID="submit"
        accessibilityRole="button"
        accessibilityState={{ disabled: sending }}
        disabled={sending}
        onPress={submit}
        style={[styles.button, { backgroundColor: c.accent, opacity: sending ? 0.6 : 1 }]}
      >
        <Text style={[styles.buttonLabel, { color: c.onAccent }]}>{sending ? 'Sending…' : 'Send for review'}</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  form: { paddingHorizontal: 20, paddingBottom: 24, gap: 16 },
  kinds: { flexDirection: 'row', borderWidth: 1, borderRadius: 12, padding: 3 },
  kind: { flex: 1, minHeight: 44, borderRadius: 9, alignItems: 'center', justifyContent: 'center' },
  kindLabel: { fontSize: 15, fontWeight: '600' },
  label: { fontSize: 15, fontWeight: '600', marginBottom: 6 },
  input: { minHeight: 48, borderWidth: 1, borderRadius: 10, paddingHorizontal: 14, paddingVertical: 12, fontSize: 16 },
  multiline: { minHeight: 96, textAlignVertical: 'top' },
  error: { fontSize: 14, marginTop: 4 },
  notice: { fontSize: 16, lineHeight: 23 },
  button: { minHeight: 50, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  buttonLabel: { fontSize: 17, fontWeight: '600' },
});

import { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import Ionicons from '@expo/vector-icons/Ionicons';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';

import { API_URL } from './api';
import SubmitForm from './SubmitForm';
import { usePalette } from './theme';

const LISTS = [
  { key: 'recipes', label: 'Recipes', icon: 'book', Card: RecipeCard },
  { key: 'dishes', label: 'Dishes', icon: 'restaurant', Card: DishCard },
  { key: 'cuisines', label: 'Cuisines', icon: 'globe', Card: CuisineCard },
];

const SUBMIT = { key: 'submit', label: 'Submit', icon: 'add-circle' };
const TABS = [...LISTS, SUBMIT];

async function fetchAll() {
  const entries = await Promise.all(
    LISTS.map(async ({ key }) => {
      const response = await fetch(`${API_URL}/${key}/`);
      if (!response.ok) throw new Error(`${key}: HTTP ${response.status}`);
      return [key, await response.json()];
    })
  );
  return Object.fromEntries(entries);
}

function CountryFilter({ countries, value, onChange }) {
  const c = usePalette();
  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      style={styles.filter}
      contentContainerStyle={styles.filterContent}
    >
      {[null, ...countries].map(country => {
        const active = country === value;
        return (
          <Pressable
            key={country ?? ''}
            testID={`country-${country ?? 'all'}`}
            accessibilityRole="button"
            accessibilityLabel={country ? `Show ${country} only` : 'Show all countries'}
            accessibilityState={{ selected: active }}
            onPress={() => onChange(country)}
            style={[
              styles.chip,
              { borderColor: active ? c.accent : c.line, backgroundColor: active ? c.accent : c.card },
            ]}
          >
            <Text style={[styles.chipLabel, { color: active ? c.onAccent : c.text }]}>{country ?? 'All'}</Text>
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

function Card({ title, subtitle, children }) {
  const c = usePalette();
  return (
    <View style={[styles.card, { backgroundColor: c.card, borderColor: c.line }]}>
      <Text accessibilityRole="header" style={[styles.cardTitle, { color: c.text }]}>{title}</Text>
      {subtitle ? <Text style={[styles.body, { color: c.muted }]}>{subtitle}</Text> : null}
      {children}
    </View>
  );
}

function Section({ label, children }) {
  const c = usePalette();
  return (
    <View style={styles.section}>
      <Text style={[styles.sectionLabel, { color: c.text }]}>{label}</Text>
      <Text style={[styles.body, { color: c.text }]}>{children}</Text>
    </View>
  );
}

function RecipeCard({ item }) {
  return (
    <Card title={item.title} subtitle={`${item.dish}, ${item.cuisine}`}>
      <Section label="Ingredients">{item.ingredients}</Section>
      <Section label="Instructions">{item.instructions}</Section>
    </Card>
  );
}

function DishCard({ item }) {
  return (
    <Card title={item.name} subtitle={item.cuisine}>
      <Section label="Recipes">{item.recipes.join('\n') || 'No recipes yet.'}</Section>
    </Card>
  );
}

function CuisineCard({ item }) {
  return (
    <Card title={item.name}>
      <Section label="Dishes">{item.dishes.join('\n') || 'No dishes yet.'}</Section>
    </Card>
  );
}

function Home() {
  const c = usePalette();
  const [tab, setTab] = useState(TABS[0]);
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [chosenCountry, setCountry] = useState(null);

  const countries = [...new Set((data?.cuisines ?? []).map(item => item.country).filter(Boolean))].sort();
  // Falls back to all if a refresh removes the chosen country.
  const country = countries.includes(chosenCountry) ? chosenCountry : null;

  const load = useCallback(async () => {
    try {
      setData(await fetchAll());
      setFailed(false);
    } catch (error) {
      console.warn('Could not load data:', error.message);
      setFailed(true);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const refresh = async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  };

  const errorMessage = (
    <View style={styles.message}>
      <Text style={[styles.body, { color: c.text }]}>Couldn't reach the server.</Text>
      <Pressable accessibilityRole="button" onPress={refresh} disabled={refreshing} style={styles.retry}>
        <Text style={[styles.body, { color: c.accent }]}>{refreshing ? 'Trying…' : 'Try again'}</Text>
      </Pressable>
    </View>
  );

  return (
    <SafeAreaView style={[styles.screen, { backgroundColor: c.bg }]}>
      <StatusBar style="auto" />
      <Text accessibilityRole="header" style={[styles.title, { color: c.text }]}>{tab.label}</Text>

      {/* Stays mounted so a half-written submission survives switching tabs. */}
      <View style={[styles.content, tab !== SUBMIT && styles.hidden]}>
        <SubmitForm />
      </View>

      {tab !== SUBMIT && countries.length > 0 ? (
        <CountryFilter countries={countries} value={country} onChange={setCountry} />
      ) : null}

      <View style={[styles.content, tab === SUBMIT && styles.hidden]}>
        {tab === SUBMIT ? null : data ? (
          <FlatList
            key={`${tab.key}-${country}`}
            data={country ? data[tab.key].filter(item => item.country === country) : data[tab.key]}
            keyExtractor={item => String(item.id)}
            renderItem={({ item }) => <tab.Card item={item} />}
            contentContainerStyle={styles.list}
            refreshing={refreshing}
            onRefresh={refresh}
            ListHeaderComponent={failed ? errorMessage : null}
            ListEmptyComponent={
              <Text style={[styles.body, { color: c.muted }]}>No {tab.label.toLowerCase()} {country ? `from ${country} ` : ''}yet.</Text>
            }
          />
        ) : failed ? (
          errorMessage
        ) : (
          <ActivityIndicator style={styles.message} color={c.accent} />
        )}
      </View>

      <View accessibilityRole="tablist" style={[styles.tabBar, { borderColor: c.line }]}>
        {TABS.map(t => {
          const active = t.key === tab.key;
          const color = active ? c.accent : c.muted;
          return (
            <Pressable
              key={t.key}
              testID={`tab-${t.key}`}
              accessibilityRole="tab"
              accessibilityLabel={t.label}
              accessibilityState={{ selected: active }}
              onPress={() => setTab(t)}
              style={styles.tab}
            >
              <Ionicons name={active ? t.icon : `${t.icon}-outline`} size={24} color={color} />
              <Text style={[styles.tabLabel, { color }]}>{t.label}</Text>
            </Pressable>
          );
        })}
      </View>
    </SafeAreaView>
  );
}

export default function App() {
  return (
    <SafeAreaProvider>
      <Home />
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  title: { fontSize: 34, fontWeight: '700', paddingHorizontal: 20, paddingTop: 8, paddingBottom: 12 },
  content: { flex: 1 },
  hidden: { display: 'none' },
  filter: { flexGrow: 0, marginBottom: 12 },
  filterContent: { paddingHorizontal: 20, gap: 8 },
  chip: { minHeight: 44, borderWidth: 1, borderRadius: 22, paddingHorizontal: 18, justifyContent: 'center' },
  chipLabel: { fontSize: 15, fontWeight: '600' },
  list: { paddingHorizontal: 20, paddingBottom: 20, gap: 16 },
  card: { padding: 20, borderWidth: 1, borderRadius: 14 },
  cardTitle: { fontSize: 20, fontWeight: '600', marginBottom: 2 },
  section: { marginTop: 14 },
  sectionLabel: { fontSize: 15, fontWeight: '600', marginBottom: 2 },
  body: { fontSize: 16, lineHeight: 23 },
  message: { padding: 20, alignItems: 'center' },
  retry: { minHeight: 44, justifyContent: 'center' },
  tabBar: { flexDirection: 'row', borderTopWidth: 1 },
  tab: { flex: 1, minHeight: 50, paddingTop: 8, alignItems: 'center', justifyContent: 'center' },
  tabLabel: { fontSize: 12, marginTop: 2 },
});

import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import { listProperties } from "../api/properties";
import type { Property, RootStackParamList } from "../types";

type Props = NativeStackScreenProps<RootStackParamList, "Properties">;

export default function PropertiesListScreen({ navigation }: Props) {
  const [properties, setProperties] = useState<Property[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadProperties = useCallback(async () => {
    try {
      setError("");
      setProperties(await listProperties());
    } catch (requestError) {
      setError(
        requestError instanceof Error ? requestError.message : "خطا در دریافت ملک‌ها",
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    const unsubscribe = navigation.addListener("focus", loadProperties);
    void loadProperties();
    return unsubscribe;
  }, [loadProperties, navigation]);

  const renderProperty = ({ item }: { item: Property }) => (
    <Pressable
      accessibilityRole="button"
      onPress={() =>
        navigation.navigate("PropertyDetail", { propertyId: item.id })
      }
      style={styles.card}
    >
      <Text style={styles.title}>{item.title}</Text>
      <Text style={styles.detail}>
        {item.category} · {item.district}
      </Text>
      <Text style={styles.price}>
        ${item.priceUsd.toLocaleString()} · {item.priceAfn.toLocaleString()} افغانی
      </Text>
      <Text style={styles.deed}>{item.deed}</Text>
    </Pressable>
  );

  return (
    <SafeAreaView style={styles.screen} edges={["bottom"]}>
      <View style={styles.header}>
        <Text style={styles.office}>خیرخانه، کابل</Text>
        <Pressable
          accessibilityRole="button"
          onPress={() => navigation.navigate("AddProperty")}
          style={styles.addButton}
        >
          <Text style={styles.addText}>+ ثبت ملک</Text>
        </Pressable>
      </View>
      {loading ? (
        <ActivityIndicator size="large" color="#134e4a" />
      ) : error ? (
        <View style={styles.message}>
          <Text style={styles.error}>{error}</Text>
          <Pressable onPress={() => void loadProperties()}>
            <Text style={styles.retry}>تلاش دوباره</Text>
          </Pressable>
        </View>
      ) : (
        <FlatList
          data={properties}
          keyExtractor={(item) => String(item.id)}
          renderItem={renderProperty}
          contentContainerStyle={styles.list}
          ListEmptyComponent={
            <Text style={styles.message}>هنوز ملکی ثبت نشده است.</Text>
          }
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={() => {
                setRefreshing(true);
                void loadProperties();
              }}
            />
          }
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#f5f7f6", direction: "rtl" },
  header: {
    padding: 18,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  office: { color: "#475569", writingDirection: "rtl" },
  addButton: {
    backgroundColor: "#134e4a",
    borderRadius: 10,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  addText: { color: "#fff", fontWeight: "700", writingDirection: "rtl" },
  list: { paddingHorizontal: 16, paddingBottom: 24 },
  card: {
    backgroundColor: "#fff",
    borderRadius: 14,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: "#e2e8f0",
  },
  title: { fontSize: 18, fontWeight: "700", color: "#0f172a", writingDirection: "rtl" },
  detail: { marginTop: 8, color: "#475569", writingDirection: "rtl" },
  price: { marginTop: 12, color: "#134e4a", fontWeight: "700" },
  deed: { alignSelf: "flex-start", marginTop: 10, color: "#7c2d12", writingDirection: "rtl" },
  message: { padding: 24, alignItems: "center" },
  error: { color: "#b91c1c", textAlign: "center" },
  retry: { color: "#134e4a", fontWeight: "700", marginTop: 12 },
});

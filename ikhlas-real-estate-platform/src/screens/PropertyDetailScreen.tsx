import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Image,
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import { getProperty } from "../api/properties";
import { apiUrl, OFFICIAL_CONTACTS } from "../config";
import type { Property, RootStackParamList } from "../types";

type Props = NativeStackScreenProps<RootStackParamList, "PropertyDetail">;
type Language = "fa" | "ps" | "en";

const labels: Record<
  Language,
  { description: string; call: string; whatsapp: string; legalDeed: string; customaryDeed: string }
> = {
  fa: {
    description: "توضیحات",
    call: "تماس مستقیم",
    whatsapp: "واتساپ",
    legalDeed: "قباله شرعی",
    customaryDeed: "عرفی",
  },
  ps: {
    description: "توضیحات",
    call: "مستقیم زنګ",
    whatsapp: "واټس‌اپ",
    legalDeed: "شرعي قباله",
    customaryDeed: "عرفي سند",
  },
  en: {
    description: "Description",
    call: "Call office",
    whatsapp: "WhatsApp",
    legalDeed: "Legal deed",
    customaryDeed: "Customary deed",
  },
};

export default function PropertyDetailScreen({ route }: Props) {
  const [property, setProperty] = useState<Property | null>(null);
  const [language, setLanguage] = useState<Language>("fa");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getProperty(route.params.propertyId)
      .then((result) => {
        if (active) setProperty(result);
      })
      .catch((requestError: unknown) => {
        if (active) {
          setError(
            requestError instanceof Error ? requestError.message : "ملک دریافت نشد",
          );
        }
      });
    return () => {
      active = false;
    };
  }, [route.params.propertyId]);

  if (error) return <Text style={styles.message}>{error}</Text>;
  if (!property) return <ActivityIndicator style={styles.message} size="large" />;

  const phone = property.contact || OFFICIAL_CONTACTS[0];
  const whatsappNumber = phone.replace(/\D/g, "").replace(/^00/, "");
  const textDirection = language === "en" ? "ltr" : "rtl";
  const copy = labels[language];
  const deedLabel =
    property.deed === "قباله شرعی" ? copy.legalDeed : copy.customaryDeed;

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.languages}>
        {(["fa", "ps", "en"] as Language[]).map((value) => (
          <Pressable
            key={value}
            accessibilityRole="button"
            accessibilityState={{ selected: language === value }}
            onPress={() => setLanguage(value)}
            style={[styles.language, language === value && styles.selectedLanguage]}
          >
            <Text style={[styles.languageText, language === value && styles.selectedText]}>
              {value === "fa" ? "دری" : value === "ps" ? "پښتو" : "EN"}
            </Text>
          </Pressable>
        ))}
      </View>
      {property.images.length > 0 ? (
        <FlatList
          horizontal
          data={property.images}
          keyExtractor={(image, index) => `${image}-${index}`}
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.gallery}
          renderItem={({ item }) => (
            <Image source={{ uri: apiUrl(item) }} style={styles.image} />
          )}
        />
      ) : (
        <View style={styles.noImage}>
          <Text style={styles.noImageText}>تصویر ثبت نشده</Text>
        </View>
      )}
      <Text style={[styles.title, { writingDirection: textDirection }]}>
        {property.title}
      </Text>
      <Text style={[styles.meta, { writingDirection: textDirection }]}>
        {property.category} · {property.district}
      </Text>
      <View style={styles.badge}>
        <Text style={styles.badgeText}>{deedLabel}</Text>
      </View>
      <Text style={styles.price}>${property.priceUsd.toLocaleString()} USD</Text>
      <Text style={styles.afn}>{property.priceAfn.toLocaleString()} افغانی</Text>
      <Text style={[styles.descriptionHeading, { writingDirection: textDirection }]}>
        {copy.description}
      </Text>
      <Text style={[styles.description, { writingDirection: textDirection }]}>
        {property.description || "—"}
      </Text>
      <View style={styles.actions}>
        <Pressable
          accessibilityRole="button"
          onPress={() => void Linking.openURL(`tel:${phone}`)}
          style={styles.callButton}
        >
          <Text style={styles.actionText}>{copy.call}</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() =>
            void Linking.openURL(`https://wa.me/${whatsappNumber}`)
          }
          style={styles.whatsappButton}
        >
          <Text style={styles.actionText}>{copy.whatsapp}</Text>
        </Pressable>
      </View>
      <Text style={styles.officeNumbers}>
        {OFFICIAL_CONTACTS.join("  ·  ")}
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#fff" },
  content: { paddingBottom: 32, direction: "rtl" },
  languages: {
    flexDirection: "row",
    justifyContent: "center",
    padding: 12,
    gap: 8,
  },
  language: { borderWidth: 1, borderColor: "#cbd5e1", borderRadius: 8, padding: 8 },
  selectedLanguage: { backgroundColor: "#134e4a", borderColor: "#134e4a" },
  languageText: { color: "#334155" },
  selectedText: { color: "#fff" },
  gallery: { paddingHorizontal: 12, gap: 10 },
  image: { width: 320, height: 230, borderRadius: 14, backgroundColor: "#e2e8f0" },
  noImage: {
    height: 180,
    marginHorizontal: 16,
    borderRadius: 14,
    backgroundColor: "#f1f5f9",
    alignItems: "center",
    justifyContent: "center",
  },
  noImageText: { color: "#64748b", writingDirection: "rtl" },
  title: { marginHorizontal: 18, marginTop: 18, fontSize: 23, fontWeight: "700", color: "#0f172a" },
  meta: { marginHorizontal: 18, marginTop: 8, color: "#475569" },
  badge: {
    alignSelf: "flex-start",
    marginHorizontal: 18,
    marginTop: 14,
    borderRadius: 20,
    backgroundColor: "#fef3c7",
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  badgeText: { color: "#92400e", fontWeight: "700", writingDirection: "rtl" },
  price: { marginHorizontal: 18, marginTop: 18, fontSize: 20, color: "#134e4a", fontWeight: "700" },
  afn: { marginHorizontal: 18, marginTop: 4, color: "#475569" },
  descriptionHeading: { marginHorizontal: 18, marginTop: 24, fontWeight: "700", fontSize: 17 },
  description: { marginHorizontal: 18, marginTop: 8, lineHeight: 24, color: "#334155" },
  actions: { flexDirection: "row", marginHorizontal: 18, marginTop: 24, gap: 10 },
  callButton: { flex: 1, backgroundColor: "#134e4a", padding: 13, borderRadius: 10, alignItems: "center" },
  whatsappButton: { flex: 1, backgroundColor: "#15803d", padding: 13, borderRadius: 10, alignItems: "center" },
  actionText: { color: "#fff", fontWeight: "700" },
  officeNumbers: { margin: 18, color: "#64748b", textAlign: "center" },
  message: { padding: 24, textAlign: "center" },
});

import React, { useState } from "react";
import {
  ActivityIndicator,
  Alert,
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import * as ImagePicker from "expo-image-picker";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import { createProperty, uploadPropertyImages, type SelectedImage } from "../api/properties";
import { OFFICIAL_CONTACTS, USD_TO_AFN } from "../config";
import type { PropertyDraft, RootStackParamList } from "../types";

type Props = NativeStackScreenProps<RootStackParamList, "AddProperty">;

export default function AddPropertyScreen({ navigation }: Props) {
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("فروشی");
  const [district, setDistrict] = useState("");
  const [deed, setDeed] = useState("قباله شرعی");
  const [priceUsd, setPriceUsd] = useState("");
  const [description, setDescription] = useState("");
  const [contact, setContact] = useState<string>(OFFICIAL_CONTACTS[0]);
  const [images, setImages] = useState<SelectedImage[]>([]);
  const [saving, setSaving] = useState(false);
  const afnPreview = (Number(priceUsd) || 0) * USD_TO_AFN;

  async function pickImages() {
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      allowsMultipleSelection: true,
      quality: 0.85,
    });
    if (result.canceled) return;
    setImages(
      result.assets.map((asset, index) => ({
        uri: asset.uri,
        name: asset.fileName || `property-${Date.now()}-${index}.jpg`,
        type: asset.mimeType || "image/jpeg",
      })),
    );
  }

  async function submit() {
    const numericPrice = Number(priceUsd);
    if (!title.trim() || !district.trim() || !Number.isFinite(numericPrice) || numericPrice < 0) {
      Alert.alert("اطلاعات نادرست", "عنوان، ناحیه و قیمت معتبر را وارد کنید.");
      return;
    }
    setSaving(true);
    try {
      const draft: PropertyDraft = {
        title: title.trim(),
        category,
        district: district.trim(),
        deed,
        priceUsd: numericPrice,
        description: description.trim(),
        contact: contact.trim(),
      };
      const created = await createProperty(draft);
      if (images.length > 0) {
        await uploadPropertyImages(created.id, images);
      }
      navigation.popToTop();
    } catch (requestError) {
      Alert.alert(
        "ثبت ناموفق",
        requestError instanceof Error ? requestError.message : "خطا در ثبت ملک",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.form}>
      <Text style={styles.label}>عنوان ملک</Text>
      <TextInput value={title} onChangeText={setTitle} style={styles.input} />
      <Text style={styles.label}>نوع معامله</Text>
      <View style={styles.options}>
        {["فروشی", "کرایی", "گرویی"].map((option) => (
          <Option key={option} selected={category === option} label={option} onPress={() => setCategory(option)} />
        ))}
      </View>
      <Text style={styles.label}>ناحیه / محل</Text>
      <TextInput value={district} onChangeText={setDistrict} style={styles.input} />
      <Text style={styles.label}>سند ملک</Text>
      <View style={styles.options}>
        {["قباله شرعی", "عرفی"].map((option) => (
          <Option key={option} selected={deed === option} label={option} onPress={() => setDeed(option)} />
        ))}
      </View>
      <Text style={styles.label}>قیمت (دالر)</Text>
      <TextInput
        value={priceUsd}
        onChangeText={setPriceUsd}
        keyboardType="decimal-pad"
        style={styles.input}
        placeholder="0"
      />
      <Text style={styles.preview}>پیش‌نمایش: {afnPreview.toLocaleString()} افغانی</Text>
      <Text style={styles.label}>توضیحات</Text>
      <TextInput
        value={description}
        onChangeText={setDescription}
        style={[styles.input, styles.multiline]}
        multiline
      />
      <Text style={styles.label}>شماره تماس</Text>
      <TextInput
        value={contact}
        onChangeText={setContact}
        keyboardType="phone-pad"
        style={styles.input}
      />
      <Pressable style={styles.secondaryButton} onPress={() => void pickImages()}>
        <Text style={styles.secondaryText}>انتخاب تصاویر ({images.length})</Text>
      </Pressable>
      {images.length > 0 && (
        <ScrollView horizontal contentContainerStyle={styles.previewImages}>
          {images.map((image) => (
            <Image key={image.uri} source={{ uri: image.uri }} style={styles.thumbnail} />
          ))}
        </ScrollView>
      )}
      <Pressable
        accessibilityRole="button"
        disabled={saving}
        onPress={() => void submit()}
        style={[styles.submit, saving && styles.disabled]}
      >
        {saving ? <ActivityIndicator color="#fff" /> : <Text style={styles.submitText}>ثبت ملک</Text>}
      </Pressable>
    </ScrollView>
  );
}

function Option({
  label,
  selected,
  onPress,
}: {
  label: string;
  selected: boolean;
  onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected }}
      onPress={onPress}
      style={[styles.option, selected && styles.selectedOption]}
    >
      <Text style={[styles.optionText, selected && styles.selectedOptionText]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#f5f7f6" },
  form: { padding: 18, paddingBottom: 36, direction: "rtl" },
  label: { marginBottom: 7, marginTop: 14, fontWeight: "700", color: "#1e293b", writingDirection: "rtl" },
  input: {
    borderColor: "#cbd5e1",
    borderWidth: 1,
    backgroundColor: "#fff",
    padding: 12,
    borderRadius: 9,
    textAlign: "right",
    writingDirection: "rtl",
  },
  options: { flexDirection: "row", gap: 8 },
  option: { borderWidth: 1, borderColor: "#cbd5e1", borderRadius: 8, paddingHorizontal: 12, paddingVertical: 9 },
  selectedOption: { backgroundColor: "#134e4a", borderColor: "#134e4a" },
  optionText: { color: "#334155", writingDirection: "rtl" },
  selectedOptionText: { color: "#fff" },
  preview: { marginTop: 8, color: "#134e4a", fontWeight: "600", textAlign: "right" },
  multiline: { minHeight: 100, textAlignVertical: "top" },
  secondaryButton: { marginTop: 18, padding: 13, borderRadius: 9, borderWidth: 1, borderColor: "#134e4a", alignItems: "center" },
  secondaryText: { color: "#134e4a", fontWeight: "700", writingDirection: "rtl" },
  previewImages: { gap: 8, paddingVertical: 12 },
  thumbnail: { width: 90, height: 90, borderRadius: 8 },
  submit: { backgroundColor: "#134e4a", borderRadius: 10, marginTop: 18, padding: 14, alignItems: "center" },
  disabled: { opacity: 0.6 },
  submitText: { color: "#fff", fontWeight: "700", writingDirection: "rtl" },
});

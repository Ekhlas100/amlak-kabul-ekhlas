export type Property = {
  id: number;
  title: string;
  category: string;
  district: string;
  deed: string;
  priceUsd: number;
  priceAfn: number;
  description: string;
  contact: string;
  images: string[];
};

export type PropertyDraft = Omit<Property, "id" | "priceAfn" | "images">;

export type RootStackParamList = {
  Properties: undefined;
  PropertyDetail: { propertyId: number };
  AddProperty: undefined;
};

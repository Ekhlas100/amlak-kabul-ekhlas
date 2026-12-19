import { apiUrl } from "../config";
import type { Property, PropertyDraft } from "../types";

async function readResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `API request failed (${response.status})`);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export async function listProperties(): Promise<Property[]> {
  return readResponse<Property[]>(await fetch(apiUrl("/properties")));
}

export async function getProperty(propertyId: number): Promise<Property> {
  return readResponse<Property>(
    await fetch(apiUrl(`/properties/${propertyId}`)),
  );
}

export async function createProperty(draft: PropertyDraft): Promise<Property> {
  return readResponse<Property>(
    await fetch(apiUrl("/properties"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(draft),
    }),
  );
}

export type SelectedImage = {
  uri: string;
  name: string;
  type: string;
};

export async function uploadPropertyImages(
  propertyId: number,
  images: SelectedImage[],
): Promise<Property> {
  const form = new FormData();
  for (const image of images) {
    form.append("images", {
      uri: image.uri,
      name: image.name,
      type: image.type,
    } as unknown as Blob);
  }
  return readResponse<Property>(
    await fetch(apiUrl(`/properties/${propertyId}/images`), {
      method: "POST",
      body: form,
    }),
  );
}

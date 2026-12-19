import React from "react";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import AddPropertyScreen from "../screens/AddPropertyScreen";
import PropertiesListScreen from "../screens/PropertiesListScreen";
import PropertyDetailScreen from "../screens/PropertyDetailScreen";
import type { RootStackParamList } from "../types";

const Stack = createNativeStackNavigator<RootStackParamList>();

export default function AppNavigator() {
  return (
    <Stack.Navigator
      initialRouteName="Properties"
      screenOptions={{
        headerTitleAlign: "center",
        headerStyle: { backgroundColor: "#134e4a" },
        headerTintColor: "#fff",
      }}
    >
      <Stack.Screen
        name="Properties"
        component={PropertiesListScreen}
        options={{ title: "رهنمای معاملات اخلاص" }}
      />
      <Stack.Screen
        name="PropertyDetail"
        component={PropertyDetailScreen}
        options={{ title: "جزئیات ملک" }}
      />
      <Stack.Screen
        name="AddProperty"
        component={AddPropertyScreen}
        options={{ title: "ثبت ملک جدید" }}
      />
    </Stack.Navigator>
  );
}

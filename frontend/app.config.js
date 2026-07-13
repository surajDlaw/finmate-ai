export default {
  expo: {
    name: "frontend",
    slug: "frontend",
    version: "1.0.0",
    orientation: "portrait",
    userInterfaceStyle: "automatic",

    web: {
      bundler: "metro",
      output: "static",
      favicon: "./assets/images/favicon.png"
    },

    plugins: [
      "expo-router",
      [
        "expo-splash-screen",
        {
          image: "./assets/images/splash-icon.png",
          imageWidth: 200,
          resizeMode: "contain",
          backgroundColor: "#000" // ✅ FIXED (no weird symbol)
        }
      ]
    ],

    experiments: {
      typedRoutes: true
    },

    // ✅ MOST IMPORTANT PART
    extra: {
      EXPO_PUBLIC_SUPABASE_URL: "https://cksgkwixmgikzvsgrtx.supabase.co",
      EXPO_PUBLIC_SUPABASE_ANON_KEY: "sb_publishable_0hH79E8ZhTVlj3YOCdX7jQ_P7IB3he2"
    }
  }
}
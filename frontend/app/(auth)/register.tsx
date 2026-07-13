import { View, Text, TextInput, TouchableOpacity } from "react-native"
import { useState } from "react"
import { useRouter } from "expo-router"
import { useAuthStore } from "../../store/authStore"

export default function Register() {
  const router = useRouter()
  const register = useAuthStore((state) => state.register)

  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")

  const handleRegister = async () => {
    try {
      await register(email, password, name)
      alert("Account created!")
      router.push("/(auth)/login")
    } catch (err: any) {
      alert(err.message)
    }
  }

  return (
    <View style={{
      flex: 1,
      backgroundColor: "#020617",
      padding: 20,
      justifyContent: "center"
    }}>
      <Text style={{
        color: "white",
        fontSize: 32,
        fontWeight: "bold",
        marginBottom: 10
      }}>
        Create Account
      </Text>

      <Text style={{ color: "#94a3b8", marginBottom: 30 }}>
        Sign up to continue
      </Text>

      <TextInput
        placeholder="Enter your name"
        placeholderTextColor="#64748b"
        value={name}
        onChangeText={setName}
        style={input}
      />

      <TextInput
        placeholder="Enter your email"
        placeholderTextColor="#64748b"
        value={email}
        onChangeText={setEmail}
        style={input}
      />

      <TextInput
        placeholder="Enter your password"
        placeholderTextColor="#64748b"
        secureTextEntry
        value={password}
        onChangeText={setPassword}
        style={input}
      />

      <TouchableOpacity style={button} onPress={handleRegister}>
        <Text style={{ color: "white", fontWeight: "bold" }}>
          Sign Up
        </Text>
      </TouchableOpacity>

      <TouchableOpacity onPress={() => router.push("/(auth)/login")}>
        <Text style={{
          color: "#22c55e",
          marginTop: 15,
          textAlign: "center"
        }}>
          Already have an account? Login
        </Text>
      </TouchableOpacity>
    </View>
  )
}

const input = {
  backgroundColor: "#1e293b",
  padding: 15,
  borderRadius: 10,
  color: "white",
  marginBottom: 15
}

const button = {
  backgroundColor: "#10b981",
  padding: 15,
  borderRadius: 10,
  alignItems: "center"
}
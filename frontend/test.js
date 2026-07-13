import { createClient } from '@supabase/supabase-js'

const supabase = createClient(
  "https://cksgkwkixmgikzvsgrtx.supabase.co",
  "sb_publishable_0hH79E8ZhTVlj3YOCdX7jQ_P7IB3he2"
)

async function test() {
  const { data, error } = await supabase.auth.signUp({
    email: "demo123@gmail.com",
    password: "123456"
  })

  console.log("DATA:", data)
  console.log("ERROR:", error)
}

test()
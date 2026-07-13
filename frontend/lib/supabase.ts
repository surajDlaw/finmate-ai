import { createClient } from '@supabase/supabase-js'

const supabaseUrl = "https://jxlfmbgtxfynzeszenwc.supabase.co"
const supabaseAnonKey = "sb_publishable_gLrIoDABXH8ZiObF2PUbug_RVcrDqwS"

export const supabase = createClient(supabaseUrl, supabaseAnonKey)
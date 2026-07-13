import { create } from 'zustand';
import { supabase } from '../lib/supabase';

export interface Expense {
  id: string;
  amount: number;
  description: string; // Mapped from 'title' in Supabase
  category: string;
  date: string; // Mapped from 'created_at' in Supabase
  user_id: string;
  created_at: string;
}

interface ExpenseState {
  expenses: Expense[];
  isLoading: boolean;
  fetchExpenses: () => Promise<void>;
  addExpense: (amount: number, description: string, category?: string) => Promise<void>;
  updateExpense: (id: string, amount?: number, description?: string, category?: string) => Promise<void>;
  deleteExpense: (id: string) => Promise<void>;
}

export const useExpenseStore = create<ExpenseState>((set, get) => ({
  expenses: [],
  isLoading: false,

  fetchExpenses: async () => {
    try {
      set({ isLoading: true });
      
      const { data, error } = await supabase
        .from('expenses')
        .select('*')
        .order('created_at', { ascending: false });

      if (error) throw error;

      // Map Supabase fields to our app interface
      const mappedExpenses: Expense[] = (data || []).map((expense: any) => ({
        id: expense.id,
        amount: expense.amount,
        description: expense.title, // Map title to description
        category: expense.category,
        date: expense.created_at,
        user_id: expense.user_id,
        created_at: expense.created_at,
      }));

      set({ expenses: mappedExpenses, isLoading: false });
    } catch (error) {
      console.error('Failed to fetch expenses:', error);
      set({ isLoading: false });
    }
  },

  addExpense: async (amount: number, description: string, category?: string) => {
  try {
    console.log("========== START ==========");

    const {
      data: { user },
      error: userError,
    } = await supabase.auth.getUser();

    console.log("USER ERROR:", userError);
    console.log("USER:", user);

    if (!user) {
      throw new Error("User is not logged in");
    }

    const { data, error } = await supabase
      .from("expenses")
      .insert({
        amount: amount,
        title: description,
        category: category || "Others",
        user_id: user.id,
      })
      .select();

    console.log("INSERT DATA:", data);
    console.log("INSERT ERROR:", error);

    if (error) throw error;

    await get().fetchExpenses();

    console.log("========== END ==========");
  } catch (e) {
    console.log("FULL ERROR:", e);
    throw e;
  }
},
  updateExpense: async (id: string, amount?: number, description?: string, category?: string) => {
    try {
      const updateData: any = {};
      if (amount !== undefined) updateData.amount = amount;
      if (description !== undefined) updateData.title = description; // Map description to title
      if (category !== undefined) updateData.category = category;

      const { data, error } = await supabase
        .from('expenses')
        .update(updateData)
        .eq('id', id)
        .select()
        .single();

      if (error) throw error;

      // Map the returned data
      const updatedExpense: Expense = {
        id: data.id,
        amount: data.amount,
        description: data.title, // Map title to description
        category: data.category,
        date: data.created_at,
        user_id: data.user_id,
        created_at: data.created_at,
      };

      set({
        expenses: get().expenses.map((exp) => (exp.id === id ? updatedExpense : exp)),
      });
    } catch (error) {
      console.error('Failed to update expense:', error);
      throw error;
    }
  },

  deleteExpense: async (id: string) => {
    try {
      const { error } = await supabase
        .from('expenses')
        .delete()
        .eq('id', id);

      if (error) throw error;

      set({ expenses: get().expenses.filter((exp) => exp.id !== id) });
    } catch (error) {
      console.error('Failed to delete expense:', error);
      throw error;
    }
  },
}));

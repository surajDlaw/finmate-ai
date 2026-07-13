import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  RefreshControl,
  ActivityIndicator,
  Dimensions,
} from 'react-native';
import { useState, useCallback, useMemo } from 'react';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useExpenseStore } from '../../store/expenseStore';
import { PieChart, BarChart } from 'react-native-gifted-charts';
import { useFocusEffect } from '@react-navigation/native';

const screenWidth = Dimensions.get('window').width;

export default function Dashboard() {
  const { expenses, fetchExpenses } = useExpenseStore();
  const [refreshing, setRefreshing] = useState(false);
  const [isInitialLoad, setIsInitialLoad] = useState(true);

  const loadData = async () => {
    await fetchExpenses();
    setIsInitialLoad(false);
  };

  // Refresh data when screen comes into focus
  useFocusEffect(
    useCallback(() => {
      loadData();
    }, [])
  );

  const onRefresh = async () => {
    setRefreshing(true);
    await loadData();
    setRefreshing(false);
  };

  // Calculate monthly stats from expenses
  const monthlyStats = useMemo(() => {
    const now = new Date();
    const startOfMonth = new Date(now.getFullYear(), now.getMonth(), 1);
    
    const currentMonthExpenses = expenses.filter(exp => {
      const expDate = new Date(exp.date);
      return expDate >= startOfMonth;
    });

    const total = currentMonthExpenses.reduce((sum, exp) => sum + exp.amount, 0);
    const count = currentMonthExpenses.length;
    
    const categories: { [key: string]: number } = {};
    currentMonthExpenses.forEach(exp => {
      categories[exp.category] = (categories[exp.category] || 0) + exp.amount;
    });

    const month = now.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });

    return { total, count, categories, month };
  }, [expenses]);

  const getCategoryColor = (category: string) => {
    const colors: { [key: string]: string } = {
      Food: '#FF6B6B',
      Transport: '#4ECDC4',
      Shopping: '#FFE66D',
      Bills: '#95E1D3',
      Entertainment: '#F38181',
      Health: '#AA96DA',
      Education: '#FCBAD3',
      Others: '#9CA3AF',
    };
    return colors[category] || '#9CA3AF';
  };

  const pieData = monthlyStats && monthlyStats.total > 0
    ? Object.entries(monthlyStats.categories).map(([category, value]) => ({
        value: value,
        color: getCategoryColor(category),
        label: category,
        text: `₹${value.toFixed(0)}`,
      }))
    : [];

  const barData = monthlyStats && monthlyStats.total > 0
    ? Object.entries(monthlyStats.categories)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 5)
        .map(([category, value]) => ({
          value: value,
          label: category.substring(0, 3),
          frontColor: getCategoryColor(category),
        }))
    : [];

  if (isInitialLoad) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#00D09E" />
        <Text style={styles.loadingText}>Loading dashboard...</Text>
      </View>
    );
  }

  const hasExpenses = monthlyStats && monthlyStats.total > 0;

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView
        style={styles.container}
        contentContainerStyle={styles.scrollContent}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="#00D09E" />}
        showsVerticalScrollIndicator={false}
      >
        {/* Header */}
        <View style={styles.header}>
          <Text style={styles.title}>Dashboard</Text>
          <Text style={styles.subtitle}>{monthlyStats?.month || 'January 2026'}</Text>
        </View>

        {/* Summary Cards */}
        <View style={styles.cardsContainer}>
          <View style={[styles.card, styles.totalCard]}>
            <Text style={styles.cardLabel}>Total Spent</Text>
            <Text style={styles.cardValue}>₹{monthlyStats?.total.toFixed(2) || '0.00'}</Text>
            <View style={styles.cardBadge}>
              <Text style={styles.badgeText}>This Month</Text>
            </View>
          </View>

          <View style={styles.row}>
            <View style={[styles.card, styles.smallCard]}>
              <View style={styles.iconContainer}>
                <View style={[styles.iconCircle, { backgroundColor: '#00D09E20' }]}>
                  <Text style={styles.iconText}>📊</Text>
                </View>
              </View>
              <Text style={styles.cardLabel}>Expenses</Text>
              <Text style={styles.cardValueSmall}>{monthlyStats?.count || 0}</Text>
            </View>

            <View style={[styles.card, styles.smallCard]}>
              <View style={styles.iconContainer}>
                <View style={[styles.iconCircle, { backgroundColor: '#FF6B6B20' }]}>
                  <Text style={styles.iconText}>🏷️</Text>
                </View>
              </View>
              <Text style={styles.cardLabel}>Categories</Text>
              <Text style={styles.cardValueSmall}>
                {monthlyStats ? Object.keys(monthlyStats.categories).length : 0}
              </Text>
            </View>
          </View>
        </View>

        {/* Charts */}
        {hasExpenses ? (
          <>
            <View style={styles.chartCard}>
              <View style={styles.chartHeader}>
                <Text style={styles.chartTitle}>Category Breakdown</Text>
                <View style={styles.chartBadge}>
                  <Text style={styles.chartBadgeText}>Pie Chart</Text>
                </View>
              </View>
              <View style={styles.chartContainer}>
                <PieChart
                  data={pieData}
                  donut
                  radius={85}
                  innerRadius={55}
                  centerLabelComponent={() => (
                    <View>
                      <Text style={styles.centerLabel}>₹{monthlyStats?.total.toFixed(0)}</Text>
                      <Text style={styles.centerSubLabel}>Total</Text>
                    </View>
                  )}
                />
              </View>
              <View style={styles.legendContainer}>
                {pieData.map((item, index) => (
                  <View key={index} style={styles.legendItem}>
                    <View style={[styles.legendDot, { backgroundColor: item.color }]} />
                    <Text style={styles.legendText}>{item.label}</Text>
                    <Text style={styles.legendValue}>₹{item.value.toFixed(0)}</Text>
                  </View>
                ))}
              </View>
            </View>

            <View style={styles.chartCard}>
              <View style={styles.chartHeader}>
                <Text style={styles.chartTitle}>Top Categories</Text>
                <View style={styles.chartBadge}>
                  <Text style={styles.chartBadgeText}>Bar Chart</Text>
                </View>
              </View>
              <View style={styles.barChartContainer}>
                <BarChart
                  data={barData}
                  width={screenWidth - 80}
                  height={200}
                  barWidth={40}
                  spacing={20}
                  noOfSections={4}
                  yAxisThickness={0}
                  xAxisThickness={1}
                  xAxisColor="#374151"
                  yAxisTextStyle={{ color: '#9CA3AF', fontSize: 11 }}
                  xAxisLabelTextStyle={{ color: '#9CA3AF', fontSize: 12 }}
                  hideRules
                  roundedTop
                  barBorderRadius={8}
                />
              </View>
            </View>
          </>
        ) : (
          <View style={styles.emptyState}>
            <View style={styles.emptyIconContainer}>
              <Text style={styles.emptyIcon}>💰</Text>
            </View>
            <Text style={styles.emptyText}>No expenses yet</Text>
            <Text style={styles.emptySubText}>Start tracking your spending{'\n'}to see beautiful insights</Text>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#0A0F1E',
  },
  loadingContainer: {
    flex: 1,
    backgroundColor: '#0A0F1E',
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    marginTop: 16,
    fontSize: 14,
    color: '#9CA3AF',
  },
  container: {
    flex: 1,
  },
  scrollContent: {
    padding: 20,
    paddingBottom: 40,
  },
  header: {
    marginBottom: 28,
  },
  title: {
    fontSize: 32,
    fontWeight: '700',
    color: '#FFFFFF',
    letterSpacing: -0.5,
  },
  subtitle: {
    fontSize: 15,
    color: '#9CA3AF',
    marginTop: 6,
    fontWeight: '500',
  },
  cardsContainer: {
    gap: 16,
    marginBottom: 28,
  },
  card: {
    backgroundColor: '#1F2937',
    borderRadius: 20,
    padding: 24,
    borderWidth: 1,
    borderColor: '#374151',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 5,
  },
  totalCard: {
    backgroundColor: '#00D09E',
    borderColor: '#00D09E',
    position: 'relative',
  },
  cardBadge: {
    position: 'absolute',
    top: 16,
    right: 16,
    backgroundColor: 'rgba(255, 255, 255, 0.2)',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
  },
  badgeText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: '600',
  },
  row: {
    flexDirection: 'row',
    gap: 16,
  },
  smallCard: {
    flex: 1,
  },
  iconContainer: {
    marginBottom: 12,
  },
  iconCircle: {
    width: 48,
    height: 48,
    borderRadius: 24,
    alignItems: 'center',
    justifyContent: 'center',
  },
  iconText: {
    fontSize: 22,
  },
  cardLabel: {
    fontSize: 13,
    color: '#FFFFFF',
    opacity: 0.85,
    marginBottom: 8,
    fontWeight: '500',
    letterSpacing: 0.3,
  },
  cardValue: {
    fontSize: 36,
    fontWeight: '700',
    color: '#FFFFFF',
    letterSpacing: -1,
  },
  cardValueSmall: {
    fontSize: 28,
    fontWeight: '700',
    color: '#FFFFFF',
    letterSpacing: -0.5,
  },
  chartCard: {
    backgroundColor: '#1F2937',
    borderRadius: 20,
    padding: 24,
    borderWidth: 1,
    borderColor: '#374151',
    marginBottom: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.2,
    shadowRadius: 6,
    elevation: 3,
  },
  chartHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 20,
  },
  chartTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#FFFFFF',
    letterSpacing: -0.3,
  },
  chartBadge: {
    backgroundColor: '#374151',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 10,
  },
  chartBadgeText: {
    color: '#9CA3AF',
    fontSize: 11,
    fontWeight: '600',
  },
  chartContainer: {
    alignItems: 'center',
    marginVertical: 20,
  },
  centerLabel: {
    fontSize: 22,
    fontWeight: '700',
    color: '#FFFFFF',
    textAlign: 'center',
  },
  centerSubLabel: {
    fontSize: 12,
    color: '#9CA3AF',
    textAlign: 'center',
    marginTop: 2,
  },
  legendContainer: {
    flexDirection: 'column',
    gap: 12,
    marginTop: 20,
  },
  legendItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  legendDot: {
    width: 14,
    height: 14,
    borderRadius: 7,
  },
  legendText: {
    fontSize: 14,
    color: '#D1D5DB',
    flex: 1,
    fontWeight: '500',
  },
  legendValue: {
    fontSize: 14,
    color: '#FFFFFF',
    fontWeight: '600',
  },
  barChartContainer: {
    alignItems: 'center',
    marginTop: 10,
  },
  emptyState: {
    paddingVertical: 60,
    paddingHorizontal: 40,
    alignItems: 'center',
  },
  emptyIconContainer: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: '#1F2937',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 20,
  },
  emptyIcon: {
    fontSize: 36,
  },
  emptyText: {
    fontSize: 20,
    fontWeight: '600',
    color: '#FFFFFF',
    marginBottom: 8,
  },
  emptySubText: {
    fontSize: 14,
    color: '#9CA3AF',
    textAlign: 'center',
    lineHeight: 20,
  },
});

#!/bin/bash
# 完整测试运行脚本
# 运行所有测试并生成报告

echo "=================================="
echo "波浪驱动选股策略系统 - 完整测试"
echo "=================================="
echo ""

# 创建输出目录
mkdir -p outputs/reports
mkdir -p outputs/logs

# 记录开始时间
START_TIME=$(date +%s)

# 测试计数器
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试函数
run_test() {
    local test_name=$1
    local test_cmd=$2
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    echo ""
    echo "=================================="
    echo "测试 $TOTAL_TESTS: $test_name"
    echo "=================================="
    
    if eval "$test_cmd" > outputs/logs/${test_name// /_}.log 2>&1; then
        PASSED_TESTS=$((PASSED_TESTS + 1))
        echo -e "${GREEN}✓ $test_name 通过${NC}"
        return 0
    else
        FAILED_TESTS=$((FAILED_TESTS + 1))
        echo -e "${RED}✗ $test_name 失败${NC}"
        echo "查看日志: outputs/logs/${test_name// /_}.log"
        return 1
    fi
}

# 运行所有测试
run_test "Tushare 连接测试" "python tests/test_tushare.py"
run_test "系统功能测试" "python tests/test_system.py"
run_test "Phase 1 验证测试" "python tests/verify_phase1.py"
run_test "优化版波浪识别器测试" "python tests/test_enhanced_detector.py"
run_test "过滤规则验证" "python tests/verify_filter_rules.py"
run_test "Phase 2 特征工程测试" "python tests/test_phase2_feature_engineer.py"
run_test "Phase 3 选股器测试" "python tests/test_phase3_stock_selector.py"
run_test "Phase 4 回测引擎测试" "python tests/test_phase4_backtest_engine.py"
run_test "Phase 5 优化器测试" "python tests/test_phase5_optimizer.py"
run_test "Phase 6 风险管理测试" "python tests/test_phase6_risk_manager.py"

# 计算运行时间
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))
MINUTES=$((DURATION / 60))
SECONDS=$((DURATION % 60))

# 输出总结
echo ""
echo "=================================="
echo "测试总结"
echo "=================================="
echo "总测试数: $TOTAL_TESTS"
echo -e "${GREEN}通过: $PASSED_TESTS${NC}"
if [ $FAILED_TESTS -gt 0 ]; then
    echo -e "${RED}失败: $FAILED_TESTS${NC}"
fi
echo "运行时间: ${MINUTES}分 ${SECONDS}秒"
echo ""

# 生成测试报告
cat > outputs/reports/test_summary.txt << EOF
波浪驱动选股策略系统 - 测试摘要
================================

测试时间: $(date)
总测试数: $TOTAL_TESTS
通过: $PASSED_TESTS
失败: $FAILED_TESTS
运行时间: ${MINUTES}分 ${SECONDS}秒

详细日志目录: outputs/logs/

测试清单:
1. Tushare 连接测试
2. 系统功能测试
3. Phase 1 验证测试
4. 优化版波浪识别器测试
5. 过滤规则验证
6. Phase 2 特征工程测试
7. Phase 3 选股器测试
8. Phase 4 回测引擎测试
9. Phase 5 优化器测试
10. Phase 6 风险管理测试
EOF

# 判断总体结果
if [ $FAILED_TESTS -eq 0 ]; then
    echo -e "${GREEN}=================================="
    echo "✅ 所有测试通过！"
    echo "==================================${NC}"
    exit 0
else
    echo -e "${RED}=================================="
    echo "❌ 有测试失败，请查看日志"
    echo "==================================${NC}"
    exit 1
fi

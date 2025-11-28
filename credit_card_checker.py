#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
信用卡检查器
使用 Luhn 算法验证信用卡号码，并识别信用卡类型
"""

import re
from typing import Optional, Tuple


class CreditCardChecker:
    """信用卡检查器类"""
    
    # 信用卡类型及其识别规则
    CARD_TYPES = {
        'Visa': {
            'prefixes': ['4'],
            'lengths': [13, 16]
        },
        'MasterCard': {
            'prefixes': ['51', '52', '53', '54', '55', '2221', '2222', '2223', 
                        '2224', '2225', '2226', '2227', '2228', '2229', '223', 
                        '224', '225', '226', '227', '228', '229', '23', '24', 
                        '25', '26', '270', '271', '2720'],
            'lengths': [16]
        },
        'American Express': {
            'prefixes': ['34', '37'],
            'lengths': [15]
        },
        'Discover': {
            'prefixes': ['6011', '622126', '622127', '622128', '622129', 
                        '62213', '62214', '62215', '62216', '62217', '62218', 
                        '62219', '6222', '6223', '6224', '6225', '6226', 
                        '6227', '6228', '62290', '62291', '622920', '622921', 
                        '622922', '622923', '622924', '622925', '644', '645', 
                        '646', '647', '648', '649', '65'],
            'lengths': [16, 19]
        },
        'JCB': {
            'prefixes': ['3528', '3529', '353', '354', '355', '356', '357', '358'],
            'lengths': [16]
        },
        'Diners Club': {
            'prefixes': ['300', '301', '302', '303', '304', '305', '36', '38'],
            'lengths': [14]
        },
        'Maestro': {
            'prefixes': ['5018', '5020', '5038', '5893', '6304', '6759', '6761', '6762', '6763'],
            'lengths': [12, 13, 14, 15, 16, 17, 18, 19]
        }
    }
    
    def __init__(self):
        """初始化信用卡检查器"""
        pass
    
    def clean_card_number(self, card_number: str) -> str:
        """
        清理信用卡号码，移除空格和连字符
        
        Args:
            card_number: 原始信用卡号码
            
        Returns:
            清理后的信用卡号码
        """
        return re.sub(r'[\s-]', '', card_number)
    
    def luhn_check(self, card_number: str) -> bool:
        """
        使用 Luhn 算法验证信用卡号码
        
        Args:
            card_number: 信用卡号码
            
        Returns:
            如果号码有效返回 True，否则返回 False
        """
        # 移除所有非数字字符
        card_number = self.clean_card_number(card_number)
        
        # 检查是否只包含数字
        if not card_number.isdigit():
            return False
        
        # Luhn 算法
        def luhn_sum(n):
            """计算 Luhn 校验和"""
            total = 0
            reverse_digits = [int(d) for d in str(n)][::-1]
            
            for i, digit in enumerate(reverse_digits):
                if i % 2 == 1:  # 从右往左，偶数位置（索引为奇数）
                    doubled = digit * 2
                    total += doubled if doubled < 10 else doubled - 9
                else:
                    total += digit
            
            return total
        
        return luhn_sum(card_number) % 10 == 0
    
    def identify_card_type(self, card_number: str) -> Optional[str]:
        """
        识别信用卡类型
        
        Args:
            card_number: 信用卡号码
            
        Returns:
            信用卡类型名称，如果无法识别则返回 None
        """
        card_number = self.clean_card_number(card_number)
        
        if not card_number.isdigit():
            return None
        
        card_length = len(card_number)
        
        # 按前缀长度从长到短排序，优先匹配长前缀
        for card_type, rules in self.CARD_TYPES.items():
            if card_length not in rules['lengths']:
                continue
            
            for prefix in sorted(rules['prefixes'], key=len, reverse=True):
                if card_number.startswith(prefix):
                    return card_type
        
        return None
    
    def validate(self, card_number: str) -> Tuple[bool, Optional[str], str]:
        """
        完整验证信用卡号码
        
        Args:
            card_number: 信用卡号码
            
        Returns:
            元组 (是否有效, 卡类型, 消息)
        """
        card_number = self.clean_card_number(card_number)
        
        # 检查基本格式
        if not card_number:
            return False, None, "错误：信用卡号码不能为空"
        
        if not card_number.isdigit():
            return False, None, "错误：信用卡号码只能包含数字"
        
        if len(card_number) < 12 or len(card_number) > 19:
            return False, None, f"错误：信用卡号码长度无效（{len(card_number)}位）"
        
        # 识别卡类型
        card_type = self.identify_card_type(card_number)
        
        # Luhn 算法验证
        is_valid = self.luhn_check(card_number)
        
        if is_valid:
            if card_type:
                message = f"✓ 有效 - 类型：{card_type}"
            else:
                message = "✓ 有效 - 类型：未知"
        else:
            if card_type:
                message = f"✗ 无效 - 类型：{card_type}（Luhn 校验失败）"
            else:
                message = "✗ 无效 - Luhn 校验失败"
        
        return is_valid, card_type, message
    
    def mask_card_number(self, card_number: str, visible_digits: int = 4) -> str:
        """
        遮蔽信用卡号码，只显示最后几位
        
        Args:
            card_number: 信用卡号码
            visible_digits: 可见的位数（默认4位）
            
        Returns:
            遮蔽后的信用卡号码
        """
        card_number = self.clean_card_number(card_number)
        
        if len(card_number) <= visible_digits:
            return '*' * len(card_number)
        
        masked = '*' * (len(card_number) - visible_digits) + card_number[-visible_digits:]
        
        # 格式化：每4位一组
        formatted = ' '.join([masked[i:i+4] for i in range(0, len(masked), 4)])
        return formatted


def main():
    """主函数 - 命令行接口"""
    checker = CreditCardChecker()
    
    print("=" * 60)
    print("信用卡检查器")
    print("=" * 60)
    print("输入信用卡号码进行验证（输入 'q' 退出）")
    print()
    
    while True:
        try:
            card_input = input("请输入信用卡号码: ").strip()
            
            if card_input.lower() in ['q', 'quit', 'exit', '退出']:
                print("再见！")
                break
            
            if not card_input:
                continue
            
            # 验证
            is_valid, card_type, message = checker.validate(card_input)
            
            # 显示结果
            print()
            print(f"结果: {message}")
            print(f"号码: {checker.mask_card_number(card_input)}")
            if card_type:
                print(f"类型: {card_type}")
            print()
            print("-" * 60)
            print()
            
        except KeyboardInterrupt:
            print("\n\n再见！")
            break
        except Exception as e:
            print(f"错误: {e}")
            print()


if __name__ == "__main__":
    main()

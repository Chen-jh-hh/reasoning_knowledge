# reasoning_knowledge/scorer.py

from reasoning_knowledge.crud import ReasoningKnowledgeCRUD
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
# from action.action import Action


class ResultScorer:
    """对 UI-Tars 结果打分并写入 reasoning_knowledge"""
    
    def __init__(self, llm: ChatOpenAI, db_factory, target_length: int = 200, alpha: float = 0.001):
        # super().__init__(name="resultscorer", description="增强任务", llm=llm)
        self.llm = llm
        self.db_factory = db_factory
        self.target_length = target_length
        self.alpha = alpha

    def _length_reward(self, result_text: str, success: bool) -> float:
        """
        长度惩罚奖励函数：只有在成功时才应用长度惩罚
        公式：r_length = r_acc - α * max(0, l - l_target) + β * s
        其中 r_acc = 1（正确），否则为 0
        """
        if not success:
            return 0.0
        
        # 计算实际长度（以 token 数或字符数为准，这里用单词数近似）
        length = len(result_text.split())
        penalty = self.alpha * max(0, length - self.target_length)
        step_count = len(result_text.split('.'))  # 粗略估算步骤数
        beta = 0.05  # 步骤奖励系数
        step_bonus = beta * min(step_count, 10)  # 设置上限避免过度奖励
        
        reward = max(0.0, 1.0 - penalty + step_bonus)
        return round(reward, 4)

    async def score_failure(self, task_text: str, step_text: str, error_text: str) -> float:
        """
        当任务失败时，使用 LLM 评估失败程度，返回 0~0.5 分数
        """
        prompt = [
            SystemMessage(content="你是测试结果评估助手，只返回数字得分（0~0.5）。"),
            HumanMessage(content=(
                "请为下面的失败步骤打分，0~0.5，保留两位小数，仅输出数字：\n"
                f"任务: {task_text}\n"
                f"步骤: {step_text}\n"
                f"错误: {error_text}\n"
                "评分规则：\n"
                "- 严重/完全失败: 0~0.05\n"
                "- 部分完成但关键失败: 0.05~0.1\n"
                "- 基本完成但有异常: 0.1~0.25\n"
                "- 关键完成但有异常: 0.25~0.4\n"
                "- 轻微异常: 0.4~0.5\n"
                "只输出数字。"
            ))
        ]
        try:
            resp = await self.llm.ainvoke(prompt)
            score = float(str(resp.content).strip())
            # 确保分数在0~0.5范围内
            return max(0.0, min(0.5, score))
        except Exception as e:
            print(f"LLM 打分失败: {e}")
            return 0.0

    async def score_step(self, task_text: str, step_text: str, result_text: str, success: bool, error_text: str = "", executed_steps: int = 0) -> float:
        """
        主要接口：对单个步骤结果打分
        参数:
            task_text: 整体任务描述
            step_text: 当前步骤描述
            result_text: 执行结果文本
            success: 是否成功
            error_text: 错误信息（失败时提供）
            executed_steps: 实际执行的步骤数
        返回:
            最终得分 (0~1)
        """
        if success:
            # 成功：使用长度惩罚机制，传入实际执行的步骤数
            return self._length_reward(result_text, True, executed_steps)
        else:
            # 失败：使用 LLM 评估
            return await self.score_failure(task_text, step_text, error_text)

    def log_score(self, task_text: str, step_text: str, result_text: str, reward: float):
        """
        将打分结果写入 reasoning_knowledge 数据库
        """
        db = next(self.db_factory())
        try:
            crud = ReasoningKnowledgeCRUD(db)
            crud.insert_ui_tars_score(
                task_text=task_text,
                step_text=step_text,
                result_text=result_text,
                reward=reward,
            )
            print(f"[打分入库] 任务: {task_text}\n 步骤: {step_text}")
        except Exception as e:
            print(f"[打分入库失败] {e}")
        finally:
            db.close()

import logging

logger = logging.getLogger(__name__)


class RankingService:
    def calculate_score(self, responses, extracted_info):
        breakdown = {}
        total_weight = 0
        weighted_score = 0

        for i, item in enumerate(responses):
            scores = self._score_response(item["question"], item["answer"], extracted_info)
            breakdown[f"question_{i}"] = scores

            q_weight = scores.get("relevance", 0) / 100.0 * 0.4 + 0.3
            q_score = (
                scores.get("completeness", 50) * 0.4
                + scores.get("clarity", 50) * 0.3
                + scores.get("relevance", 50) * 0.3
            )
            weighted_score += q_score * q_weight
            total_weight += q_weight

        overall = round(weighted_score / total_weight, 1) if total_weight > 0 else 0
        overall = max(0, min(100, overall))

        extracted_fields = {k: v for k, v in extracted_info.items() if v is not None}
        completeness_bonus = min(15, len(extracted_fields) * 3)
        overall = min(100, overall + completeness_bonus)

        return {
            "overall_score": round(overall, 1),
            "breakdown": breakdown,
        }

    def _score_response(self, question, answer, extracted_info):
        completeness = self._score_completeness(question, answer)
        clarity = self._score_clarity(answer)
        relevance = self._score_relevance(question, answer)

        return {
            "completeness": completeness,
            "clarity": clarity,
            "relevance": relevance,
        }

    def _score_completeness(self, question, answer):
        if not answer or len(answer) < 5:
            return 10
        if len(answer) < 20:
            return 40
        if len(answer) < 50:
            return 65
        if len(answer) < 100:
            return 80
        return 95

    def _score_clarity(self, answer):
        if not answer:
            return 0
        words = answer.split()
        if len(words) < 3:
            return 20
        avg_word_len = sum(len(w) for w in words) / len(words)
        if avg_word_len < 3:
            return 50
        if avg_word_len > 12:
            return 40
        return 75

    def _score_relevance(self, question, answer):
        if not answer:
            return 0
        q_words = set(question.lower().replace("?", "").replace("।", "").split())
        a_words = set(answer.lower().split())
        overlap = len(q_words & a_words)
        if overlap == 0:
            return 30
        if overlap <= 2:
            return 60
        return 85

    def rank_candidates(self, scored_interviews):
        sorted_ints = sorted(scored_interviews, key=lambda x: x["score"], reverse=True)
        for i, item in enumerate(sorted_ints):
            item["rank"] = i + 1
            if item["score"] >= 80:
                item["tier"] = "excellent"
            elif item["score"] >= 60:
                item["tier"] = "good"
            elif item["score"] >= 40:
                item["tier"] = "average"
            else:
                item["tier"] = "poor"
        return sorted_ints

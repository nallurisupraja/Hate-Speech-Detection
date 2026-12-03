import torch
import re
from transformers import pipeline
from difflib import SequenceMatcher


class TextRewriter:


    def __init__(self):

        device = 0 if torch.cuda.is_available() else -1

        self.rewriter = pipeline(
            "text2text-generation",
            model="google/flan-t5-base",
            device=device
        )


    def rewrite(self, text, label):

        if label == "neutral":
            return text


        prompt = f"""
Rewrite this statement into a respectful and neutral sentence.

Rules:
1. Remove hate, insult, and discrimination.
2. Do not attack any person or group.
3. Keep the original topic.
4. Keep the meaning but remove hostility.
5. Return only the rewritten sentence.

Statement:
{text}

Rewrite:
"""


        try:

            result = self.rewriter(
                prompt,
                max_length=80,
                min_length=10,
                num_beams=8,
                do_sample=False,
                repetition_penalty=1.5,
                no_repeat_ngram_size=3
            )


            output = result[0]["generated_text"].strip()


            if self.invalid_output(
                text,
                output
            ):

                return self.rule_based_rewrite(text)


            return output


        except Exception as e:

            print(
                "Rewrite Error:",
                e
            )

            return self.rule_based_rewrite(text)



    def invalid_output(
        self,
        original,
        output
    ):

        if len(output) < 5:
            return True


        similarity = SequenceMatcher(
            None,
            original.lower(),
            output.lower()
        ).ratio()


        if similarity > 0.80:
            return True


        return False



    def rule_based_rewrite(
        self,
        text
    ):


        replacements = {


            # Hate / discrimination patterns

            r"all immigrants are ruining this country":
            "Some people have concerns about immigration policies",


            r"should just go back where they came from":
            "the topic should be discussed respectfully",


            r"go back where they came from":
            "their country of origin",



            # General offensive words

            r"\bidiot\b":
            "person with a different opinion",


            r"\bstupid\b":
            "not appropriate",


            r"\bdumb\b":
            "unclear",


            r"\bfool\b":
            "individual",


            r"\bhate\b":
            "strongly disagree with",


            r"\bshut up\b":
            "please allow others to speak",


            r"\buseless\b":
            "needs improvement",


            r"\bterrible\b":
            "not satisfactory"

        }


        result = text


        for bad, good in replacements.items():

            result = re.sub(
                bad,
                good,
                result,
                flags=re.IGNORECASE
            )


        return result
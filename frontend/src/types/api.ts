export interface QuestionRequest {
  question: string;
}

export interface StructuredAnswer {
  answer: string;
  key_points: string[];
}

export type QuestionResponse =
  | {
      status: "success";
      result: StructuredAnswer;
      message: null;
    }
  | {
      status: "fallback";
      result: StructuredAnswer;
      message: string;
    };

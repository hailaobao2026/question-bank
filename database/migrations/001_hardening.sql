USE question_bank;

ALTER TABLE user MODIFY password_hash VARCHAR(255) NOT NULL;
ALTER TABLE user_operation_log ADD COLUMN tenant_id BIGINT NOT NULL DEFAULT 1 AFTER user_id;
CREATE INDEX idx_operation_tenant ON user_operation_log(tenant_id, created_at);

ALTER TABLE paper_question
  ADD CONSTRAINT uk_paper_question UNIQUE (paper_id, question_id);

ALTER TABLE question_option
  ADD CONSTRAINT uk_question_option UNIQUE (question_id, option_key);

ALTER TABLE knowledge_point
  ADD CONSTRAINT fk_knowledge_bank FOREIGN KEY (bank_id) REFERENCES question_bank(id) ON DELETE RESTRICT;
ALTER TABLE question
  ADD CONSTRAINT fk_question_bank FOREIGN KEY (bank_id) REFERENCES question_bank(id) ON DELETE RESTRICT,
  ADD CONSTRAINT fk_question_kp FOREIGN KEY (knowledge_point_id) REFERENCES knowledge_point(id) ON DELETE RESTRICT;
ALTER TABLE question_option
  ADD CONSTRAINT fk_option_question FOREIGN KEY (question_id) REFERENCES question(id) ON DELETE CASCADE;
ALTER TABLE paper
  ADD CONSTRAINT fk_paper_bank FOREIGN KEY (bank_id) REFERENCES question_bank(id) ON DELETE RESTRICT;
ALTER TABLE paper_question
  ADD CONSTRAINT fk_paper_question_paper FOREIGN KEY (paper_id) REFERENCES paper(id) ON DELETE CASCADE,
  ADD CONSTRAINT fk_paper_question_question FOREIGN KEY (question_id) REFERENCES question(id) ON DELETE RESTRICT;
ALTER TABLE user_question_bank
  ADD CONSTRAINT fk_user_bank_user FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
  ADD CONSTRAINT fk_user_bank_bank FOREIGN KEY (bank_id) REFERENCES question_bank(id) ON DELETE CASCADE;
ALTER TABLE exam_record
  ADD CONSTRAINT fk_exam_user FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE RESTRICT,
  ADD CONSTRAINT fk_exam_paper FOREIGN KEY (paper_id) REFERENCES paper(id) ON DELETE RESTRICT;
ALTER TABLE answer_record
  ADD CONSTRAINT fk_answer_user FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE RESTRICT,
  ADD CONSTRAINT fk_answer_question FOREIGN KEY (question_id) REFERENCES question(id) ON DELETE RESTRICT,
  ADD CONSTRAINT fk_answer_exam FOREIGN KEY (exam_record_id) REFERENCES exam_record(id) ON DELETE CASCADE;
ALTER TABLE wrong_question
  ADD CONSTRAINT fk_wrong_user FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
  ADD CONSTRAINT fk_wrong_question FOREIGN KEY (question_id) REFERENCES question(id) ON DELETE RESTRICT;

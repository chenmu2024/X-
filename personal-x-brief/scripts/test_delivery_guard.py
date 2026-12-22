import unittest
from delivery_guard import plan_delivery,delivery_action
class GuardTests(unittest.TestCase):
    def test_verified_real_run_receipt_shape(self):
        p=plan_delivery({"visible_chat_message":"m","email_receipt":"e","public_archive":"g","private_archive_readback":True})
        self.assertEqual(set(p.values()),{"skip_already_handled"})
    def test_interrupted_email_does_not_block_chat(self):
        r=plan_delivery({"attempts":{"email":{"status":"reserved"}}})
        self.assertEqual(r["email"],"hold_uncertain")
        self.assertEqual(r["chat"],"reserve_before_first_attempt")
    def test_confirmation_precedes_send(self):
        self.assertEqual(delivery_action({},"email"),"reserve_before_first_attempt")
        self.assertEqual(delivery_action({"attempts":{"email":{"status":"unknown"}}},"email"),"hold_uncertain")
    def test_only_explicit_no_attempt_permits_single_correction(self):
        day={"attempts":{"email":{"status":"no_send_attempted"}}}
        self.assertEqual(delivery_action(day,"email"),"reserve_before_one_corrected_attempt")
        day["attempts"]["email"]["correction_consumed"]=True
        self.assertEqual(delivery_action(day,"email"),"hold_for_resolution")
    def test_no_resend_on_bounces(self):
        for s in ("permanent_bounce","blocked","suppressed"):
            self.assertEqual(delivery_action({"attempts":{"email":{"status":s}}},"email"),"hold_for_resolution")
    def test_malformed_state_fails_closed(self):
        self.assertEqual(delivery_action({"attempts":[]}, "email"),"hold_invalid_state")
        self.assertEqual(delivery_action({"attempts":{"email":{"status":"mystery"}}}, "email"),"hold_invalid_state")
if __name__=="__main__":unittest.main()

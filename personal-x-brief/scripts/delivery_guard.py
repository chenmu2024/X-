"""Local channel decisions; this module cannot send messages or write archives."""
CHANNELS=("chat","email","github","docs")
RECEIPT={"chat":"visible_chat_message","email":"email_receipt","github":"public_archive","docs":"private_archive_readback"}

def delivery_action(day, channel):
    if channel not in CHANNELS:
        raise ValueError("unrecognized delivery channel")
    if not isinstance(day,dict):
        return "hold_invalid_state"
    record=day.get("attempts",{})
    if not isinstance(record,dict):
        return "hold_invalid_state"
    status=record.get(channel,{})
    if not isinstance(status,dict):
        return "hold_invalid_state"
    flag=status.get("status")
    if day.get(RECEIPT[channel]) or flag in ("accepted","delivered","queued","verified"):
        return "skip_already_handled"
    if flag in ("blocked","suppressed","permanent_bounce"):
        return "hold_for_resolution"
    if flag in ("reserved","started","pending","unknown","possibly_sent"):
        return "hold_uncertain"
    if flag=="no_send_attempted":
        return "reserve_before_one_corrected_attempt" if not status.get("correction_consumed") else "hold_for_resolution"
    return "reserve_before_first_attempt" if flag is None and not status else "hold_invalid_state"

def plan_delivery(day):
    return {c:delivery_action(day,c) for c in CHANNELS}

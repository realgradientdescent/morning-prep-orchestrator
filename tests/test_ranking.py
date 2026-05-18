from morning_prep_orchestrator.models import MessageItem, NoteItem
from morning_prep_orchestrator.ranking import extract_carryover, score_message, top_messages


def test_unread_urgent_message_beats_newsletter():
    urgent = MessageItem(id='1', sender='boss@example.com', subject='Urgent blocker today', snippet='Need help ASAP', unread=True, hours_ago=1)
    newsletter = MessageItem(id='2', sender='newsletter@example.com', subject='Weekly roundup', snippet='links', unread=False, hours_ago=1)
    ranked = top_messages([newsletter, urgent])
    assert ranked[0].id == '1'
    assert score_message(urgent) > score_message(newsletter)


def test_extract_carryover_finds_todo_lines():
    note = NoteItem(path='notes.md', title='Yesterday', content='- TODO: send deck\n- Follow up on invoice blocker\n')
    carryover = extract_carryover([note])
    assert 'send deck' in carryover
    assert 'on invoice blocker' in carryover[1]

# ai_agent.py
import spacy
from ctparse import ctparse
from datetime import datetime, timedelta
from collections import defaultdict
import re

# Load a pre-trained spaCy model for English
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading spaCy model 'en_core_web_sm'...")
    spacy.cli.download("en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

class MeetingSchedulingAgent:
    def __init__(self):
        self.nlp = nlp

    def detect_intent(self, chat_history: str) -> bool:
        """
        Detects if the chat history indicates an intent to schedule a meeting.
        This is a simplified rule-based detection for demonstration.
        """
        meeting_keywords = ["schedule", "meet", "meeting", "call", "sync up", "find a time"]
        for keyword in meeting_keywords:
            if keyword in chat_history.lower():
                return True
        return False

    def extract_availability(self, chat_history: str) -> dict:
        """
        Extracts potential date and time availabilities from chat messages for each user.
        Uses spaCy for general NER and ctparse for more specific time expressions.
        Returns a dictionary like {user_id_str: [list_of_time_slots_in_seconds_since_epoch]}
        Time slots are simplified to [start_ts, end_ts] for demonstration.
        """
        availabilities = defaultdict(list)
        
        # This is a simplified parsing. In a real app, you'd iterate through structured messages
        # from the database, each with a user_id.
        # For this demo, we'll assume messages are prefixed like "User Name (ID:ObjectId): message_text"
        lines = chat_history.split('\n')
        
        for line in lines:
            # Regex to capture username, ObjectId string, and message content
            match = re.match(r"(.+) \(ID:([a-f0-9]{24})\): (.*)", line) 
            if not match:
                continue
            
            # username = match.group(1) # Not used directly for availability dict key
            user_id_str = match.group(2) # Extract the ObjectId string
            message_text = match.group(3)
            
            doc = self.nlp(message_text)
            
            ref_time = datetime.now()
            parsed_results = ctparse(message_text, ts=ref_time)
            
            if parsed_results:
                # ctparse can return multiple resolutions, take the first for simplicity
                res = parsed_results.resolution
                
                if hasattr(res, 't_from') and hasattr(res, 't_to'): # It's an interval
                    start_dt = res.t_from.dt
                    end_dt = res.t_to.dt
                elif hasattr(res, 'dt'): # It's a specific point in time
                    start_dt = res.dt
                    end_dt = res.dt + timedelta(hours=1) # Default 1 hour duration
                else:
                    continue
                
                start_ts = int(start_dt.timestamp())
                end_ts = int(end_dt.timestamp())
                availabilities[user_id_str].append([start_ts, end_ts])

        return availabilities

    def deduce_common_time(self, availabilities: dict, min_duration_seconds: int = 30 * 60) -> tuple:
        """
        Deduces a common meeting time if a majority of users agree.
        This is a simplified algorithm for demonstration.
        It finds the intersection of all available slots and then applies a majority vote.
        
        Args:
            availabilities: Dictionary of {user_id_str: [[start_ts, end_ts],...]}
            min_duration_seconds: Minimum duration required for the meeting in seconds.
            
        Returns:
            (start_time_ts, end_time_ts) if a common time is found, else None.
        """
        if not availabilities:
            return None

        # Flatten all availability slots into a single list of events
        # Each event is (timestamp, type, user_id_str)
        # type: +1 for start, -1 for end
        events =
        for user_id_str, slots in availabilities.items():
            for start, end in slots:
                events.append((start, 1, user_id_str)) # Start of availability
                events.append((end, -1, user_id_str))  # End of availability
        
        events.sort() # Sort events by timestamp

        active_users = set()
        common_slots =
        current_interval_start = None
        
        # Total number of users whose availability was considered
        total_users_with_availability = len(availabilities)
        
        # Define "majority" - e.g., more than half [1]
        majority_threshold = (total_users_with_availability // 2) + 1
        if total_users_with_availability == 0:
            majority_threshold = 0

        for timestamp, event_type, user_id_str in events:
            if event_type == 1: # Start of an availability slot
                active_users.add(user_id_str)
                if len(active_users) >= majority_threshold and current_interval_start is None:
                    current_interval_start = timestamp
            else: # End of an availability slot
                if user_id_str in active_users:
                    active_users.remove(user_id_str)
                
                if current_interval_start is not None and len(active_users) < majority_threshold:
                    # The majority condition is no longer met, so close the interval
                    interval_end = timestamp
                    if (interval_end - current_interval_start) >= min_duration_seconds:
                        common_slots.append([current_interval_start, interval_end])
                    current_interval_start = None
        
        # Handle the case where the last interval is still active and meets majority
        # This simplified sweep-line might miss the very last valid interval if it extends to the end of all events.
        # For a robust solution, consider adding a final check or a sentinel event.
        
        # Filter for slots meeting minimum duration and return the earliest
        valid_slots = [
            slot for slot in common_slots if (slot[1] - slot) >= min_duration_seconds
        ]
        
        if valid_slots:
            # Return the earliest valid slot
            earliest_slot = min(valid_slots, key=lambda x: x) # Sort by start time
            return earliest_slot
        
        return None

    def ask_follow_up_questions(self, chat_history: str) -> str:
        """
        Generates follow-up questions if information is missing. [1]
        """
        if not self.detect_intent(chat_history):
            return "I'm not sure if you're trying to schedule a meeting. Could you clarify your intent?"
        
        if not self.extract_availability(chat_history):
            return "It seems I couldn't find any specific availabilities from the chat. Could you please state your preferred dates and times for the meeting?"
            
        return "I need more information to schedule the meeting. Please provide more details about everyone's availability."
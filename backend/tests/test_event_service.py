from datetime import timedelta

from app.errors import Conflict, NotFound, ValidationFailed
from tests.helpers import NOW, DbTestCase, event_data


class CreateEventTests(DbTestCase):
    def test_create_returns_all_required_fields(self):
        event = self.make_event()
        for key in ("id", "code", "name", "venue", "category", "event_datetime", "price", "seats_available"):
            self.assertIn(key, event)
        self.assertEqual(event["seats_available"], 10)

    def test_event_code_is_normalised_to_upper_case(self):
        self.assertEqual(self.make_event(code="  con-9 ")["code"], "CON-9")

    def test_duplicate_code_is_rejected_with_clear_error(self):
        self.make_event(code="DUP-1")
        with self.assertRaises(Conflict) as ctx:
            self.make_event(code="dup-1", name="Another")
        self.assertIn("already in use", ctx.exception.message)

    def test_invalid_fields_are_rejected(self):
        bad = [{"name": " "}, {"venue": None}, {"price": -1}, {"price": "10"}, {"price": True},
               {"seats_available": -1}, {"seats_available": 1.5}, {"event_datetime": "tomorrow"}]
        for overrides in bad:
            with self.assertRaises(ValidationFailed, msg=overrides):
                self.make_event(code=f"X-{len(str(overrides))}-{id(overrides)}", **overrides)


class UpdateEventTests(DbTestCase):
    def test_partial_update_changes_only_given_fields(self):
        event = self.make_event()
        updated = self.events.update(event["id"], {"name": "Renamed", "price": 75})
        self.assertEqual((updated["name"], updated["price"], updated["venue"]), ("Renamed", 75.0, "City Arena"))

    def test_update_to_existing_code_is_rejected(self):
        self.make_event(code="A-1")
        other = self.make_event(code="B-1")
        with self.assertRaises(Conflict):
            self.events.update(other["id"], {"code": "a-1"})

    def test_update_keeping_own_code_is_allowed(self):
        event = self.make_event(code="A-1")
        self.assertEqual(self.events.update(event["id"], {"code": "a-1", "venue": "New Hall"})["venue"], "New Hall")

    def test_update_cannot_change_seats(self):
        event = self.make_event()
        self.events.update(event["id"], {"seats_available": 999})
        self.assertEqual(self.events.get(event["id"])["seats_available"], 10)

    def test_update_missing_event(self):
        with self.assertRaises(NotFound):
            self.events.update(999, {"name": "x"})


class DeleteAndSeatsTests(DbTestCase):
    def test_delete_removes_event(self):
        event = self.make_event()
        self.events.delete(event["id"])
        with self.assertRaises(NotFound):
            self.events.get(event["id"])

    def test_delete_missing_event(self):
        with self.assertRaises(NotFound):
            self.events.delete(404)

    def test_add_seats_increases_availability(self):
        event = self.make_event()
        self.assertEqual(self.events.add_seats(event["id"], 50)["seats_available"], 60)

    def test_add_seats_rejects_invalid_amounts(self):
        event = self.make_event()
        for bad in (0, -5, 2.5, "10", None, True):
            with self.assertRaises(ValidationFailed, msg=bad):
                self.events.add_seats(event["id"], bad)
        self.assertEqual(self.events.get(event["id"])["seats_available"], 10)

    def test_add_seats_missing_event(self):
        with self.assertRaises(NotFound):
            self.events.add_seats(404, 5)


class ListAndFlagsTests(DbTestCase):
    def test_list_shows_only_upcoming_events_in_date_order(self):
        later = self.make_event(code="L", event_datetime=NOW + timedelta(days=20))
        sooner = self.make_event(code="S", event_datetime=NOW + timedelta(days=2))
        self.make_event(code="P", event_datetime=NOW - timedelta(days=1))
        self.assertEqual([e["id"] for e in self.events.list_upcoming()], [sooner["id"], later["id"]])

    def test_sold_out_and_started_flags(self):
        event = self.make_event(seats_available=0)
        self.assertTrue(event["sold_out"])
        self.assertFalse(event["has_started"])
        self.clock.advance(days=11)
        self.assertTrue(self.events.get(event["id"])["has_started"])


class SearchTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.rock = self.make_event(code="R", name="Rock Night", venue="City Arena", category="concert",
                                    price=50, event_datetime=NOW + timedelta(days=5))
        self.tech = self.make_event(code="T", name="PyCon Summit", venue="Expo Centre", category="conference",
                                    price=200, event_datetime=NOW + timedelta(days=15))
        self.play = self.make_event(code="P", name="Hamlet", venue="City Theatre", category="theatre",
                                    price=20, event_datetime=NOW + timedelta(days=25))

    def ids(self, **filters):
        return sorted(e["code"] for e in self.events.search(**filters))

    def test_no_filters_returns_all_upcoming(self):
        self.assertEqual(self.ids(), ["P", "R", "T"])

    def test_name_is_partial_and_case_insensitive(self):
        self.assertEqual(self.ids(name="rock"), ["R"])

    def test_venue_partial_match(self):
        self.assertEqual(self.ids(venue="city"), ["P", "R"])

    def test_category_exact_case_insensitive(self):
        self.assertEqual(self.ids(category="CONFERENCE"), ["T"])
        self.assertEqual(self.ids(category="conf"), [])

    def test_price_range_is_inclusive(self):
        self.assertEqual(self.ids(min_price=20, max_price=50), ["P", "R"])
        self.assertEqual(self.ids(min_price=100), ["T"])

    def test_date_range_is_inclusive_of_whole_end_day(self):
        day = lambda n: (NOW + timedelta(days=n)).date().isoformat()
        self.assertEqual(self.ids(date_from=day(5), date_to=day(15)), ["R", "T"])

    def test_filters_combine_with_and(self):
        self.assertEqual(self.ids(venue="city", max_price=30), ["P"])

    def test_wildcard_characters_are_literal(self):
        self.assertEqual(self.ids(name="%"), [])

    def test_search_excludes_past_events(self):
        self.make_event(code="OLD", name="Rock Reunion", event_datetime=NOW - timedelta(days=3))
        self.assertEqual(self.ids(name="rock"), ["R"])

    def test_invalid_ranges_are_rejected(self):
        with self.assertRaises(ValidationFailed):
            self.events.search(min_price=10, max_price=5)
        with self.assertRaises(ValidationFailed):
            self.events.search(date_from="2026-12-01", date_to="2026-11-01")
        with self.assertRaises(ValidationFailed):
            self.events.search(date_from="not-a-date")

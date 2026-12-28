import unittest
from unittest.mock import patch
import hotel_lookup as h
import mac_actions as a


@patch('hotel_lookup.profiles',return_value={'Example':'Profile 3'})
class HotelTests(unittest.TestCase):
    def test_indonesian(self,_):
        result=h.parse("buka chrome dengan nama profile example dan buka situs booking.com ,dan check harga blue karma seminyak di tanggal 24 january 2027")
        params,detail=h.plan(result)
        self.assertIn("2027-01-25",detail)
        self.assertIn("--profile-directory=Profile 3",h.launch_args(params))
        self.assertIn("/hotel/id/blue-karma.en-gb.html?",params["url"])
        self.assertIn("group_adults=2",params["url"])

    def test_unrecognized(self,_):
        for profile in ("test","example2","example new"):
            with self.assertRaises(ValueError):
                h.parse(f"Open Chrome profile {profile} and find Booking.com prices for Blue Karma Seminyak on 24 January 2027")

    def test_dates(self,_):
        result=h.parse('Cek harga Blue Karma Seminyak di booking.com 31 Januari 2027 2 malam 1 dewasa')
        self.assertEqual(result['departure'],'2027-02-02')
        self.assertEqual(result['adults'],1)
        with self.assertRaises(ValueError):
            h.parse('cek harga booking.com Blue Karma Seminyak 31 Februari 2027')
        with self.assertRaises(ValueError):
            h.plan(dict(result,departure=result['arrival']))

    def test_binding(self,profiles):
        result=h.parse('Open Chrome profile Example and check Booking.com price for Blue Karma Seminyak on 24 January 2027')
        ref=a.preview("rates",result)["ref"]
        profiles.return_value={'Example':'Profile 6'}
        with self.assertRaises(ValueError):
            a.handle(dict(action='run',ref=ref))

    def test_external_url(self,_):
        result=h.parse('Booking.com price Blue Karma Seminyak 2027-01-24')
        params,_=h.plan(dict(result,hotel="Hotel & https://example.org"))
        self.assertTrue(params['url'].startswith('https://www.booking.com/searchresults.en-gb.html?ss=Hotel+%26+https%3A'))

import unittest

from fastapi import HTTPException

from server.main import ProfileInput, public_user, validated_profile_image


class ProfileFaceCardDataTests(unittest.TestCase):
    def test_public_user_excludes_large_photo_payload_from_session_data(self):
        user = public_user({
            "id": "user-1",
            "name": "Karita N",
            "email": "karita@example.com",
            "email_notifications": True,
            "profile_image": "data:image/png;base64,aGVsbG8=",
        })

        self.assertEqual(user["name"], "Karita N")
        self.assertNotIn("image", user)

    def test_profile_photo_may_be_set_or_cleared(self):
        image = "data:image/png;base64,aGVsbG8="
        self.assertEqual(validated_profile_image(image), image)
        self.assertIsNone(validated_profile_image(None))

    def test_profile_photo_rejects_unsupported_mime_type(self):
        with self.assertRaises(HTTPException):
            validated_profile_image("data:image/gif;base64,aGVsbG8=")

    def test_omitted_photo_remains_distinct_from_explicit_removal(self):
        without_photo = ProfileInput(name="User", email="user@example.com")
        remove_photo = ProfileInput(name="User", email="user@example.com", image=None)

        self.assertNotIn("image", without_photo.model_fields_set)
        self.assertIn("image", remove_photo.model_fields_set)


if __name__ == "__main__":
    unittest.main()

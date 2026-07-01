/* Geolocation + Google Maps rendering for location.html. */

let _map = null;
let _marker = null;

function getLocation() {
  if (!navigator.geolocation) {
    alert("Geolocation is not supported by your browser.");
    return;
  }

  navigator.geolocation.getCurrentPosition(
    function (position) {
      const lat = position.coords.latitude;
      const lng = position.coords.longitude;
      const center = { lat: lat, lng: lng };

      if (typeof google === "undefined" || !google.maps) {
        alert("Google Maps JS API did not load.");
        return;
      }

      _map = new google.maps.Map(document.getElementById("map"), {
        center: center,
        zoom: 16,
        mapTypeId: "roadmap",
      });

      if (_marker) {
        _marker.setMap(null);
      }

      _marker = new google.maps.Marker({
        position: center,
        map: _map,
      });
    },
    function (err) {
      alert("Failed to get location: " + (err.message || "unknown error"));
    }
  );
}


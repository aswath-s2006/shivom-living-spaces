/**
 * Shivom Living Spaces - Client-Side JavaScript
 * Academic Reference: MSc Data Science Web Development Course
 * 
 * Features:
 * 1. Mobile navigation menu toggle and accessibility
 * 2. Active link highlight and smooth scrolling
 * 3. Conditional enquiry form and client-side validation
 *    - Room and general fields follow the selected enquiry type
 *    - Name, email, Indian mobile, and message are validated before submit
 * 4. Inline error indicators and live feedback
 */

document.addEventListener('DOMContentLoaded', function () {
  'use strict';

  // =========================================================================
  // 1. Mobile Menu Toggle
  // =========================================================================
  const mobileToggle = document.getElementById('mobileMenuToggle');
  const navMenu = document.getElementById('navMenu');

  if (mobileToggle && navMenu) {
    mobileToggle.addEventListener('click', function () {
      const isExpanded = mobileToggle.getAttribute('aria-expanded') === 'true';
      mobileToggle.setAttribute('aria-expanded', !isExpanded);
      mobileToggle.classList.toggle('active');
      navMenu.classList.toggle('active');
    });

    // Close the drawer after choosing a destination, including dropdown links.
    navMenu.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () {
        mobileToggle.setAttribute('aria-expanded', 'false');
        mobileToggle.classList.remove('active');
        navMenu.classList.remove('active');
      });
    });

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && navMenu.classList.contains('active')) {
        mobileToggle.setAttribute('aria-expanded', 'false');
        mobileToggle.classList.remove('active');
        navMenu.classList.remove('active');
        mobileToggle.focus();
      }
    });

    document.addEventListener('click', function (event) {
      const accountDropdown = document.querySelector('.account-dropdown');
      if (
        accountDropdown &&
        accountDropdown.open &&
        !accountDropdown.contains(event.target)
      ) {
        accountDropdown.open = false;
      }

      if (
        window.innerWidth <= 1180 &&
        navMenu.classList.contains('active') &&
        !navMenu.contains(event.target) &&
        !mobileToggle.contains(event.target)
      ) {
        mobileToggle.setAttribute('aria-expanded', 'false');
        mobileToggle.classList.remove('active');
        navMenu.classList.remove('active');
      }
    });

    window.addEventListener('resize', function () {
      if (window.innerWidth > 1180) {
        mobileToggle.setAttribute('aria-expanded', 'false');
        mobileToggle.classList.remove('active');
        navMenu.classList.remove('active');
      }
    });
  }

  // =========================================================================
  // 2. Set Minimum Date on Move-in Date Picker (No Past Dates)
  // =========================================================================
  const moveInDateInput = document.getElementById('id_move_in_date');
  if (moveInDateInput) {
    const today = new Date();
    const yyyy = today.getFullYear();
    const mm = String(today.getMonth() + 1).padStart(2, '0');
    const dd = String(today.getDate()).padStart(2, '0');
    const todayString = `${yyyy}-${mm}-${dd}`;
    moveInDateInput.setAttribute('min', todayString);
  }

  // =========================================================================
  // 3. Enquiry Form Validation Logic
  // =========================================================================
  const enquiryForm = document.getElementById('enquiryForm');
  const alertContainer = document.getElementById('enquiryAlert');

  if (enquiryForm) {
    // Form fields
    const nameInput = document.getElementById('id_name');
    const emailInput = document.getElementById('id_email');
    const phoneInput = document.getElementById('id_phone');
    const enquiryTypeSelect = document.getElementById('id_enquiry_type');
    const roomTypeSelect = document.getElementById('id_room_type');
    const moveInDateInput = document.getElementById('id_move_in_date');
    const messageInput = document.getElementById('id_message');
    const roomFields = document.getElementById('roomEnquiryFields');
    const generalFields = document.getElementById('generalEnquiryFields');
    const messageLabel = document.getElementById('messageLabel');

    function isRoomBooking() {
      return enquiryTypeSelect && enquiryTypeSelect.value === 'room_booking';
    }

    function updateConditionalFields() {
      const roomBooking = isRoomBooking();
      if (roomFields) roomFields.hidden = !roomBooking;
      if (generalFields) generalFields.hidden = roomBooking;
      if (roomTypeSelect) roomTypeSelect.required = roomBooking;
      if (moveInDateInput) moveInDateInput.required = roomBooking;
      if (!roomBooking) {
        [roomTypeSelect, moveInDateInput].forEach(function (input) {
          if (!input) return;
          input.classList.remove('is-invalid');
          const errorElement = document.getElementById('error_' + input.name);
          if (errorElement) {
            errorElement.textContent = '';
            errorElement.classList.remove('show');
          }
        });
      }
      if (messageLabel) {
        messageLabel.textContent = roomBooking ? 'Additional Message' : 'Message';
      }
    }

    if (enquiryTypeSelect) {
      enquiryTypeSelect.addEventListener('change', updateConditionalFields);
      updateConditionalFields();
    }

    // Validation helper functions
    function validateName() {
      if (!nameInput) return true;
      const val = nameInput.value.trim();
      const errorEl = document.getElementById('error_name');

      if (!val) {
        showError(nameInput, errorEl, 'Full name is required.');
        return false;
      }
      if (val.length < 3) {
        showError(nameInput, errorEl, 'Name must be at least 3 characters long.');
        return false;
      }
      showSuccess(nameInput, errorEl);
      return true;
    }

    function validateEmail() {
      if (!emailInput) return true;
      const val = emailInput.value.trim();
      const errorEl = document.getElementById('error_email');
      const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

      if (!val) {
        showError(emailInput, errorEl, 'Email address is required.');
        return false;
      }
      if (!emailPattern.test(val)) {
        showError(emailInput, errorEl, 'Please enter a valid email address (e.g. student@example.com).');
        return false;
      }
      showSuccess(emailInput, errorEl);
      return true;
    }

    function validatePhone() {
      if (!phoneInput) return true;
      const val = phoneInput.value.trim().replace(/\s+/g, '');
      const errorEl = document.getElementById('error_phone');
      // Indian standard: 10 digits starting with 6, 7, 8, or 9
      const phonePattern = /^[6-9]\d{9}$/;

      if (!val) {
        showError(phoneInput, errorEl, 'Phone number is required.');
        return false;
      }
      if (!phonePattern.test(val)) {
        showError(phoneInput, errorEl, 'Please enter a valid 10-digit Indian phone number starting with 6-9.');
        return false;
      }
      showSuccess(phoneInput, errorEl);
      return true;
    }

    function validateEnquiryType() {
      if (!enquiryTypeSelect) return true;
      const errorEl = document.getElementById('error_enquiry_type');
      if (!enquiryTypeSelect.value) {
        showError(enquiryTypeSelect, errorEl, 'Please select an enquiry type.');
        return false;
      }
      showSuccess(enquiryTypeSelect, errorEl);
      return true;
    }

    function validateRoomType() {
      if (!roomTypeSelect || !isRoomBooking()) return true;
      const val = roomTypeSelect.value;
      const errorEl = document.getElementById('error_room_type');

      if (!val) {
        showError(roomTypeSelect, errorEl, 'Please select your preferred room type.');
        return false;
      }
      showSuccess(roomTypeSelect, errorEl);
      return true;
    }

    function validateMoveInDate() {
      if (!moveInDateInput || !isRoomBooking()) return true;
      const val = moveInDateInput.value;
      const errorEl = document.getElementById('error_move_in_date');

      if (!val) {
        showError(moveInDateInput, errorEl, 'Expected move-in date is required.');
        return false;
      }

      // Check date is not in the past
      const selectedDate = new Date(val);
      const today = new Date();
      today.setHours(0, 0, 0, 0);

      if (selectedDate < today) {
        showError(moveInDateInput, errorEl, 'Move-in date cannot be in the past.');
        return false;
      }

      showSuccess(moveInDateInput, errorEl);
      return true;
    }

    function validateMessage() {
      if (!messageInput) return true;
      const val = messageInput.value.trim();
      const errorEl = document.getElementById('error_message');

      if (!val) {
        showError(messageInput, errorEl, 'Message cannot be empty.');
        return false;
      }
      showSuccess(messageInput, errorEl);
      return true;
    }

    // UI helpers
    function showError(input, errorEl, msg) {
      input.classList.add('is-invalid');
      input.classList.remove('is-valid');
      if (errorEl) {
        errorEl.textContent = msg;
        errorEl.classList.add('show');
      }
    }

    function showSuccess(input, errorEl) {
      input.classList.remove('is-invalid');
      input.classList.add('is-valid');
      if (errorEl) {
        errorEl.textContent = '';
        errorEl.classList.remove('show');
      }
    }

    // Real-time event listeners on blur & input
    if (nameInput) {
      nameInput.addEventListener('blur', validateName);
      nameInput.addEventListener('input', function () {
        if (nameInput.classList.contains('is-invalid')) validateName();
      });
    }

    if (emailInput) {
      emailInput.addEventListener('blur', validateEmail);
      emailInput.addEventListener('input', function () {
        if (emailInput.classList.contains('is-invalid')) validateEmail();
      });
    }

    if (phoneInput) {
      phoneInput.addEventListener('blur', validatePhone);
      phoneInput.addEventListener('input', function () {
        if (phoneInput.classList.contains('is-invalid')) validatePhone();
      });
    }

    if (enquiryTypeSelect) {
      enquiryTypeSelect.addEventListener('blur', validateEnquiryType);
    }

    if (roomTypeSelect) {
      roomTypeSelect.addEventListener('change', validateRoomType);
    }

    if (moveInDateInput) {
      moveInDateInput.addEventListener('change', validateMoveInDate);
    }

    if (messageInput) {
      messageInput.addEventListener('blur', validateMessage);
    }

    // Form submit listener
    enquiryForm.addEventListener('submit', function (e) {
      // Run all validations
      const isNameValid = validateName();
      const isEmailValid = validateEmail();
      const isPhoneValid = validatePhone();
      const isTypeValid = validateEnquiryType();
      const isRoomValid = !isRoomBooking() || validateRoomType();
      const isDateValid = !isRoomBooking() || validateMoveInDate();
      const isMsgValid = validateMessage();

      const formIsValid = isNameValid && isEmailValid && isPhoneValid && isTypeValid && isRoomValid && isDateValid && isMsgValid;

      if (!formIsValid) {
        // Prevent submission and show user prompt
        e.preventDefault();

        // Focus first invalid element
        const firstInvalid = enquiryForm.querySelector('.is-invalid');
        if (firstInvalid) {
          firstInvalid.focus();
        }

        if (alertContainer) {
          alertContainer.className = 'enquiry-alert alert-error show';
          alertContainer.innerHTML = '<strong>Please correct the highlighted fields</strong> before submitting your enquiry.';
        }
      } else {
        // Form is valid. If submitting via AJAX or standard POST:
        // We allow standard form submit or handle success notification gracefully.
        if (alertContainer) {
          alertContainer.className = 'enquiry-alert alert-success show';
          alertContainer.innerHTML = '<strong>Submitting Enquiry...</strong> Thank you for your interest in Shivom Living Spaces.';
        }
      }
    });
  }

  const profileImageInput = document.getElementById('id_image');
  const profileImagePreview = document.getElementById('profileImagePreview');
  let profilePreviewUrl = null;

  if (profileImageInput && profileImagePreview) {
    profileImageInput.addEventListener('change', function () {
      const file = profileImageInput.files && profileImageInput.files[0];
      const supportedType = file && ['image/jpeg', 'image/png'].includes(file.type);
      const supportedExtension = file && /\.(jpe?g|png)$/i.test(file.name);
      if (!supportedType && !supportedExtension) {
        if (profilePreviewUrl) URL.revokeObjectURL(profilePreviewUrl);
        profilePreviewUrl = null;
        profileImagePreview.src = profileImagePreview.dataset.originalSrc;
        return;
      }

      if (profilePreviewUrl) URL.revokeObjectURL(profilePreviewUrl);
      profilePreviewUrl = URL.createObjectURL(file);
      profileImagePreview.src = profilePreviewUrl;
    });
  }

});

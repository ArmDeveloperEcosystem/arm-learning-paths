// ----------------------------------------------------------------------
//                 Azure AD B2C Configuration
// ----------------------------------------------------------------------
const POLICY          = "b2c_1a_open_public.susi";
const ENV             = "prod"; // Change to "test" for testing environment

const CLIENT_ID_TEST       = "20ede7b2-aeb1-43d4-81f9-fc1b7fbfca5e";
const CLIENT_ID_PROD       = "8234ed8a-6728-4a0b-bb7d-b2e5933e581d";
const CLIENT_ID            = ENV === "prod" ? CLIENT_ID_PROD : CLIENT_ID_TEST;

const TENANT_DOMAIN_TEST   = "armb2ctest.onmicrosoft.com";
const TENANT_DOMAIN_PROD   = "armb2c.onmicrosoft.com";
const TENANT_DOMAIN        = ENV === "prod" ? TENANT_DOMAIN_PROD : TENANT_DOMAIN_TEST;

const TENANT_ID_TEST       = "f15a8617-9b4e-41dd-8614-adea42784599";
const TENANT_ID_PROD       = "1eb62d43-db15-492b-beab-8a32f6d90351";
const TENANT_ID            = ENV === "prod" ? TENANT_ID_PROD : TENANT_ID_TEST;

const B2C_DOMAIN_TEST      = "qa-account.arm.com";
const B2C_DOMAIN_PROD      = "account.arm.com";
const B2C_DOMAIN           = ENV === "prod" ? B2C_DOMAIN_PROD : B2C_DOMAIN_TEST;
const ARM_ID_REGISTRATION_URL = "https://developer.arm.com/register";

const REDIRECT_URI    = window.location.origin + "/";
//const REDIRECT_URI    = "http://localhost/";
// const REDIRECT_URI = "https://internal.learn.arm.com/"
// const REDIRECT_URI = "https://learn.arm.com/";

const AUTHORITY = `https://${B2C_DOMAIN}/tfp/${TENANT_DOMAIN}/${POLICY}/`;
const EXPECTED_ISSUER = `https://${B2C_DOMAIN}/tfp/${TENANT_ID}/${POLICY}/v2.0/`;
const SKIP_AUTO_SIGN_IN_KEY = "learningPaths.skipAutoSignIn";
const AUTO_SIGN_IN_ATTEMPT_KEY = "learningPaths.autoSignInAttempted";

window.msalConfig = {
  auth: {
    clientId: CLIENT_ID,
    authority: AUTHORITY,
    knownAuthorities: [B2C_DOMAIN],      
    redirectUri: REDIRECT_URI,
    postLogoutRedirectUri: REDIRECT_URI
  },
  cache: {
    cacheLocation: "sessionStorage", // Switch to localStorage for better persistence across tabs after testing
    storeAuthStateInCookie: false
  },
  system: {
    allowRedirectInIframe: false,
  }
};

window.loginRequest = {
  authority: AUTHORITY,
  scopes: [
    "openid",
  ]
};

if (!window.msalInstance) {
    window.msalInstance = new msal.PublicClientApplication(window.msalConfig);
}
const msalInstance = window.msalInstance;


// ----------------------------------------------------------------------
//                 Authentication Functions
// ----------------------------------------------------------------------

function ensureDigitalDataRoot() {
  if (!window.digitalData || typeof window.digitalData !== "object") {
    window.digitalData = {};
  }
  return window.digitalData;
}

function clearDigitalDataUser() {
  const digitalData = ensureDigitalDataRoot();
  delete digitalData.user_contact_email;
  delete digitalData.user;
}

function getEmailClaimValue(claims) {
  if (!claims) return undefined;

  const value =
    claims["signInNames.emailAddress"] ||
    claims.email ||
    claims.preferred_username ||
    claims.emails;

  const emailValue = Array.isArray(value) ? value.find(Boolean) : value;
  if (typeof emailValue === "string") {
    return emailValue.trim().toLowerCase();
  }

  return undefined;
}

function isExpectedAccount(account) {
  const claims = account?.idTokenClaims;
  const policy = claims?.tfp ?? claims?.acr;

  return claims?.iss === EXPECTED_ISSUER &&
    claims?.aud === CLIENT_ID &&
    typeof policy === "string" &&
    policy.toLowerCase() === POLICY.toLowerCase();
}

function shouldAttemptAutomaticSignIn() {
  return window.armLearningPathsAutoSignInEligible === true;
}

async function tryAutomaticSignIn() {
  if (
    window.self !== window.top ||
    sessionStorage.getItem(SKIP_AUTO_SIGN_IN_KEY) ||
    sessionStorage.getItem(AUTO_SIGN_IN_ATTEMPT_KEY) ||
    !shouldAttemptAutomaticSignIn()
  ) {
    return;
  }

  // This MSAL version requires a login hint for ssoSilent. A top-level request
  // with prompt=none can reuse the B2C cookie without prompting for credentials.
  sessionStorage.setItem(AUTO_SIGN_IN_ATTEMPT_KEY, "true");
  try {
    await msalInstance.loginRedirect({ ...window.loginRequest, prompt: "none" });
    return true;
  } catch (error) {
    console.debug("Automatic Arm ID sign-in unavailable:", error);
    return false;
  }
}

async function getIdTokenClaimsForAccount(account) {
  if (!account) return null;

  if (account.idTokenClaims && typeof account.idTokenClaims === "object") {
    return account.idTokenClaims;
  }

  try {
    const tokenResponse = await msalInstance.acquireTokenSilent({
      ...window.loginRequest,
      account
    });
    return tokenResponse?.idTokenClaims || null;
  } catch (error) {
    console.log("Unable to acquire token claims silently:", error);
    return null;
  }
}

async function updateDigitalDataForCurrentUser() {
  const account = getAccount();

  if (!account) {
    clearDigitalDataUser();
    return;
  }

  const claims = await getIdTokenClaimsForAccount(account);
  if (!claims) {
    clearDigitalDataUser();
    return;
  }

  const email = getEmailClaimValue(claims);
  const digitalData = ensureDigitalDataRoot();
  delete digitalData.user_contact_email;
  delete digitalData.user;

  if (email) {
    digitalData.user_contact_email = email;
  }
}

// Auth Init on pageload
let authInitPromise;
async function initAuth() {
    if (authInitPromise) return authInitPromise; // prevent double init on same page
    authInitPromise = (async () => {
        // await msalInstance.initialize(); // recommended in newer msal-browser docs, but we don't have newest version
    
        const result = await msalInstance.handleRedirectPromise(); // safe to call every load

        if (result) sessionStorage.removeItem(AUTO_SIGN_IN_ATTEMPT_KEY);
    
        if (isExpectedAccount(result?.account)) {
          msalInstance.setActiveAccount(result.account);
        }

        if (!getAccount() && await tryAutomaticSignIn()) return;

        await updateDigitalDataForCurrentUser();
    
        renderAuthInTopNav();
        window.finishArmAuthLoading?.();
      })().catch((e) => {
        console.log("Auth init failed:", e);
        sessionStorage.removeItem(AUTO_SIGN_IN_ATTEMPT_KEY);
        clearDigitalDataUser();
        renderAuthInTopNav();
        window.finishArmAuthLoading?.();
      });
    
      return authInitPromise;
}


// Helper function
function getAccount() {
    const activeAccount = msalInstance.getActiveAccount();
    if (isExpectedAccount(activeAccount)) return activeAccount;

    const matchingAccounts = msalInstance.getAllAccounts().filter(isExpectedAccount);
    if (matchingAccounts.length === 1) {
      msalInstance.setActiveAccount(matchingAccounts[0]);
      return matchingAccounts[0];
    }

    // A missing or ambiguous account requires an explicit sign-in choice.
    msalInstance.setActiveAccount(null);
    return null;
}
  


// Access signed-in user data, return it in format ads-top-nav expects
function getSignedInNavData() {
  if (!msalInstance) return null;

  const account = getAccount();

  if (!account) return null;

  const username =
    account.name ||
    account.username ||
    "Signed in";


  return {
    signInUsername: username,
    ctaBtnLogOff: {
      enableCallback: true,
      label: "Log out",
      url: 'https://developer.arm.com/user-logout' 
    }
  };
}


// Site-wide check for signed-in user
function isUserSignedIn() {
  const account = getAccount();
  return account !== null;
}

// UI update to top nav based on auth state (login or logout options)
function renderAuthInTopNav() {

  const topnav = document.querySelector("arm-top-navigation");
  // The navigation-ready event calls this again after the component loads.
  if (!topnav?.loginRegister || !topnav.signIn) return;
  const signInData = getSignedInNavData();
  if (signInData) {
      // This signInData will now appear in the top navigation when clicking the user icon
      topnav.signIn(signInData);
  }
  else {
     var loginRegisterData = {
      login: {
        title: "Login",
        description: "Login to your account",
        ctaBtn: {
          enableCallback: true,
          label: "Login",
          url: "####",
        },
      },
      register: {
        ctaBtn: {
          enableCallback: false,
          label: "register-label",
          url: ARM_ID_REGISTRATION_URL,
        },
      },
    };
    topnav.loginRegister(loginRegisterData);
    // Add a message to inform the user about the registration option
    console.log("User is not signed in. Displaying login and registration options.");
  }

}

// ----------------------------------------------------------------------
//                 Auth Callback hooks in top nav
// ----------------------------------------------------------------------
document.addEventListener('arm-account-signout', (event) => {
    var shadowRoot = document.querySelector('arm-top-navigation').shadowRoot;
    if (shadowRoot) {
  
    const signOutButton = shadowRoot.querySelector('.js-signout-btn');
      if (signOutButton) {
        signOutButton.innerHTML = "Logging you out...";
      }
      else {
          console.log("Sign-out button not found in DOM.");
      }
    }

  clearDigitalDataUser();
  sessionStorage.setItem(SKIP_AUTO_SIGN_IN_KEY, "true");

  const account = getAccount();
  window.dispatchEvent(new Event('VFAE-logout'));

  msalInstance.logoutRedirect({
    account,
    authority: AUTHORITY,
    postLogoutRedirectUri: REDIRECT_URI
  });

});

let pendingSignIn;
async function signInWithArmId(button) {
  if (button?.getAttribute("aria-disabled") === "true") return;
  const label = button?.textContent;
  if (button) {
    button.setAttribute("aria-disabled", "true");
    if (button instanceof HTMLButtonElement) button.disabled = true;
    button.textContent = "Redirecting…";
  }

  try {
    if (!pendingSignIn) {
      sessionStorage.removeItem(SKIP_AUTO_SIGN_IN_KEY);
      pendingSignIn = msalInstance.loginRedirect({ ...loginRequest }).finally(() => {
        pendingSignIn = undefined;
      });
    }
    await pendingSignIn;
  } finally {
    if (button) {
      button.removeAttribute("aria-disabled");
      if (button instanceof HTMLButtonElement) button.disabled = false;
      button.textContent = label;
    }
  }
}

document.addEventListener("arm-account-signin", () => {
  const nav = document.querySelector("arm-top-navigation");
  const button = nav?.shadowRoot?.querySelector(".js-login-btn");
  signInWithArmId(button).catch(error => console.warn("Unable to start Arm ID sign-in:", error));
});

// Back from Arm ID can restore a page with its redirect promise still pending.
window.addEventListener("pageshow", event => {
  if (event.persisted && pendingSignIn) window.location.reload();
});

document.addEventListener("arm-top-navigation-ready", function (e) {
  // Need to reset theme as arm-top-navigation may override it
  const htmlElement = document.documentElement; 
  htmlElement.setAttribute("theme", "dark"); 

  renderAuthInTopNav();
});



// ----------------------------------------------------------------------
//                 Page Boot
// ----------------------------------------------------------------------
(async () => {
  await initAuth();   // IMPORTANT: await this before user clicks anything

})();

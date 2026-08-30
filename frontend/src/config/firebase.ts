import { initializeApp, getApps, getApp } from "firebase/app";
import { getAnalytics, isSupported } from "firebase/analytics";
import {
  getAuth,
  GoogleAuthProvider,
  signInWithPopup,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signOut,
  sendPasswordResetEmail,
  updateProfile,
  onAuthStateChanged,
  type User as FirebaseUser,
} from "firebase/auth";

export const firebaseConfig = {
  apiKey: "AIzaSyDJn1WPRkaHfgUcNexOjyca5gUqiG376Sw",
  authDomain: "ai-restoration-6f273.firebaseapp.com",
  projectId: "ai-restoration-6f273",
  storageBucket: "ai-restoration-6f273.firebasestorage.app",
  messagingSenderId: "543608956335",
  appId: "1:543608956335:web:3a1fbefbd18d536d113b5a",
  measurementId: "G-41FHLJ6MHS"
};

// Initialize Firebase App
export const app = !getApps().length ? initializeApp(firebaseConfig) : getApp();
export const auth = getAuth(app);
export const googleProvider = new GoogleAuthProvider();

googleProvider.setCustomParameters({
  prompt: 'select_account'
});

// Analytics (only where supported in browser environment)
export let analytics: ReturnType<typeof getAnalytics> | null = null;
if (typeof window !== 'undefined') {
  isSupported().then((supported) => {
    if (supported) {
      analytics = getAnalytics(app);
    }
  }).catch(() => {
    // Ignore analytics unsupported environments
  });
}

/**
 * Format Firebase Auth error codes into human-readable user messages.
 */
export function getFirebaseAuthErrorMessage(error: any): string {
  if (!error) return 'An unexpected error occurred';
  const code = error.code || '';
  
  switch (code) {
    case 'auth/invalid-email':
      return 'Please enter a valid email address.';
    case 'auth/user-disabled':
      return 'This user account has been disabled.';
    case 'auth/user-not-found':
      return 'No account found with this email.';
    case 'auth/wrong-password':
    case 'auth/invalid-credential':
      return 'Incorrect email or password. Please try again.';
    case 'auth/email-already-in-use':
      return 'An account already exists with this email address.';
    case 'auth/weak-password':
      return 'Password is too weak. Please use at least 6 characters.';
    case 'auth/operation-not-allowed':
      return 'This sign-in method is not enabled. Please enable it in your Firebase Console.';
    case 'auth/unauthorized-domain':
      return 'This domain is not authorized for Firebase Auth. Please open the app via http://localhost:5500 (or add your current domain in Firebase Console > Authentication > Settings > Authorized domains).';
    case 'auth/popup-closed-by-user':
      return 'Sign-in window was closed before completing.';
    case 'auth/popup-blocked':
      return 'Popup was blocked by the browser. Please allow popups for this site.';
    case 'auth/too-many-requests':
      return 'Too many attempts. Access to this account has been temporarily disabled. Try again later.';
    case 'auth/network-request-failed':
      return 'Network error. Please check your internet connection.';
    case 'auth/requires-recent-login':
      return 'Please sign in again to perform this sensitive action.';
    default:
      return error.message || 'Authentication failed. Please try again.';
  }
}

export {
  signInWithPopup,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signOut,
  sendPasswordResetEmail,
  updateProfile,
  onAuthStateChanged,
  type FirebaseUser,
};

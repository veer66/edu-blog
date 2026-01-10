(ns test.core
  (:require [uix.core :as uix]
            [uix.dom :as uix.dom]))

(defn app [_]
  [:div "Hello World"])

(defn ^:export hello-world []
  (uix.dom/render [app nil] (.getElementById js/document "app")))
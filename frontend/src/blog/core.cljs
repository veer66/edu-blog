(ns blog.core
  (:require [cljs-http.client :as http]
            [cljs.core.async :refer [<! go]]
            [goog.dom :as gdom]
            [goog.events :as events]
            [goog.object :as obj]
            [clojure.string :as str]))

(defonce app-state (atom {:posts [] :current-post nil :loading false}))

(defn api-call [method url & [data]]
  (let [config (cond-> {:method method :url (str "http://localhost:8000" url)}
                 data (assoc :json-params data)
                 (= method :get) (dissoc :json-params))]
    (http/request config)))

(defn fetch-posts []
  (swap! app-state assoc :loading true)
  (go
    (let [response (<! (api-call :get "/api/posts/"))
          success (get-in response [:success])
          body (get-in response [:body])]
      (if success
        (swap! app-state assoc :posts body :loading false)
        (do (println "Error fetching posts:" (get-in response [:body]))
            (swap! app-state assoc :loading false))))))

(defn create-post [post-data]
  (go
    (let [response (<! (api-call :post "/api/posts/" post-data))
          success (get-in response [:success])
          body (get-in response [:body])]
      (if success
        (do (fetch-posts)
            (swap! app-state assoc :current-post nil))
        (println "Error creating post:" (get-in response [:body]))))))

(defn update-post [post-id post-data]
  (go
    (let [response (<! (api-call :put (str "/api/posts/" post-id) post-data))
          success (get-in response [:success])
          body (get-in response [:body])]
      (if success
        (do (fetch-posts)
            (swap! app-state assoc :current-post nil))
        (println "Error updating post:" (get-in response [:body]))))))

(declare render-app) ; Forward declaration

(defn delete-post [post-id]
  (go
    (let [response (<! (api-call :delete (str "/api/posts/" post-id)))
          success (get-in response [:success])
          body (get-in response [:body])]
      (if success
        (fetch-posts)
        (println "Error deleting post:" (get-in response [:body]))))))

(defn create-element [tag attrs & children]
  (let [el (.createElement js/document tag)]
    (doseq [[k v] attrs]
      (cond
        (= k :class) (set! (.-className el) v)
        (and (keyword? k) (str/starts-with? (name k) "on"))
          (aset el (name k) v)
        :else (.setAttribute el (name k) v)))
    (doseq [child children]
      (if (string? child)
        (.appendChild el (.createTextNode js/document child))
        (.appendChild el child)))
    el))

(defn render-posts-list []
  (let [posts (:posts @app-state)
        container (create-element "div" {:class "posts-container"})]
    (if (empty? posts)
      (.appendChild container (create-element "p" nil "No posts yet. Create your first post!"))
      (doseq [post posts]
        (let [post-card (create-element "div" {:class "post-card"})
              title-el (create-element "h3" nil (:title post))
              content-el (create-element "p" nil (let [content (:content post)
                                                      excerpt (subs content 0 (min 100 (count content)))]
                                                  (if (> (count content) 100)
                                                    (str excerpt "...")
                                                    excerpt)))
              meta-el (create-element "p" {:class "post-meta"}
                                    (str "By " (:author post) " on " (subs (:created_at post) 0 10)))
              actions-div (create-element "div" {:class "post-actions"})
              edit-btn (create-element "button"
                                     {:onclick #(do (swap! app-state assoc :current-post post)
                                                   (render-app))}
                                     "Edit")
              delete-btn (create-element "button"
                                       {:onclick #(do (delete-post (:id post)))}
                                       "Delete")]
          (.appendChild actions-div edit-btn)
          (.appendChild actions-div delete-btn)
          (.appendChild post-card title-el)
          (.appendChild post-card content-el)
          (.appendChild post-card meta-el)
          (.appendChild post-card actions-div)
          (.appendChild container post-card))))
    container))

(defn render-post-form [current-post]
  (let [is-edit (and current-post (:id current-post))
        form-div (create-element "div" {:class "post-form"})
        title-state (atom (or (:title current-post) ""))
        content-state (atom (or (:content current-post) ""))
        author-state (atom (or (:author current-post) "Anonymous"))

        title-label (create-element "label" nil "Post Title:")
        title-input (create-element "input"
                                  {:type "text"
                                   :placeholder "Post Title"
                                   :value @title-state
                                   :onchange #(reset! title-state (.. % -target -value))
                                   :class "form-input"})

        content-label (create-element "label" nil "Post Content:")
        content-textarea (create-element "textarea"
                                       {:placeholder "Post Content"
                                        :value @content-state
                                        :onchange #(reset! content-state (.. % -target -value))
                                        :class "form-textarea"})

        author-label (create-element "label" nil "Author Name:")
        author-input (create-element "input"
                                   {:type "text"
                                    :placeholder "Author Name"
                                    :value @author-state
                                    :onchange #(reset! author-state (.. % -target -value))
                                    :class "form-input"})

        actions-div (create-element "div" {:class "form-actions"})
        submit-btn (create-element "button"
                                 {:onclick #(if is-edit
                                              (update-post (:id current-post) {:title @title-state :content @content-state :author @author-state})
                                              (create-post {:title @title-state :content @content-state :author @author-state}))
                                  :class "btn-primary"}
                                 (if is-edit "Update Post" "Create Post"))
        cancel-btn (if is-edit
                     (create-element "button"
                                   {:onclick #(do (swap! app-state assoc :current-post nil)
                                                 (render-app))
                                    :class "btn-secondary"}
                                   "Cancel")
                     nil)]

    ; Add event listeners to update state when inputs change
    (set! (.-onchange title-input) #(reset! title-state (.. % -target -value)))
    (set! (.-onchange content-textarea) #(reset! content-state (.. % -target -value)))
    (set! (.-onchange author-input) #(reset! author-state (.. % -target -value)))

    (.appendChild form-div (create-element "h2" nil (if is-edit "Edit Post" "Create New Post")))
    (.appendChild form-div title-label)
    (.appendChild form-div title-input)
    (.appendChild form-div content-label)
    (.appendChild form-div content-textarea)
    (.appendChild form-div author-label)
    (.appendChild form-div author-input)
    (.appendChild actions-div submit-btn)
    (when cancel-btn
      (.appendChild actions-div cancel-btn))
    (.appendChild form-div actions-div)
    form-div))

(defn render-app []
  (let [app-container (.getElementById js/document "app")
        current-post (:current-post @app-state)
        loading (:loading @app-state)

        container (create-element "div" {:class "container"})
        header (create-element "header" {:class "header"}
                        (create-element "h1" nil "Simple Blog Engine"))
        main (create-element "main" {:class "main-content"})
        footer (create-element "footer" {:class "footer"}
                        (create-element "p" nil "Simple Blog Engine"))]

    ; Clear the container
    (set! (.-innerHTML app-container) "")

    ; Add header
    (.appendChild container header)

    ; Add main content based on state
    (if loading
      (.appendChild main (create-element "div" {:class "loading"} "Loading posts..."))
      (if current-post
        (.appendChild main (render-post-form current-post))
        (.appendChild main (render-posts-list))))

    ; Add actions for creating new post if not editing
    (when-not current-post
      (let [actions-div (create-element "div" {:class "actions"})
            create-btn (create-element "button"
                                     {:onclick #(do (swap! app-state assoc :current-post {})
                                                   (render-app))
                                      :class "btn-primary"}
                                     "Create New Post")]
        (.appendChild actions-div create-btn)
        (.appendChild main actions-div)))

    ; Add main and footer
    (.appendChild container main)
    (.appendChild container footer)

    ; Append to the app container
    (.appendChild app-container container)))

(defn ^:export init []
  (fetch-posts)
  ; Add a watcher to re-render when app-state changes
  (add-watch app-state :render-watcher
    (fn [_ _ _ _]
      (render-app)))
  ; Initial render
  (render-app))
(ns blog.core
  (:require [cljs-http.client :as http]
            [cljs.core.async :refer [<! go]]
            [goog.dom :as gdom]
            [goog.events :as events]
            [goog.object :as obj]
            [clojure.string :as str]))

(defonce app-state (atom {:posts [] :current-post nil :loading false :comments {} :current-comment nil :posts-showing-comments {}}))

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

(defn fetch-comments [post-id]
  (go
    (let [response (<! (api-call :get (str "/api/posts/" post-id "/comments")))
          success (get-in response [:success])
          body (get-in response [:body])]
      (if success
        (swap! app-state update-in [:comments post-id] (constantly body))
        (println "Error fetching comments:" (get-in response [:body]))))))

(defn create-comment [post-id comment-data]
  (go
    (let [response (<! (api-call :post (str "/api/posts/" post-id "/comments") comment-data))
          success (get-in response [:success])
          body (get-in response [:body])]
      (if success
        (do (fetch-comments post-id)
            (swap! app-state assoc :current-comment nil))
        (println "Error creating comment:" (get-in response [:body]))))))

(defn update-comment [comment-id comment-data]
  (go
    (let [response (<! (api-call :put (str "/api/comments/" comment-id) comment-data))
          success (get-in response [:success])
          body (get-in response [:body])]
      (if success
        (do (fetch-comments (:post_id comment-data))
            (swap! app-state assoc :current-comment nil))
        (println "Error updating comment:" (get-in response [:body]))))))

(defn delete-comment [comment-id post-id]
  (go
    (let [response (<! (api-call :delete (str "/api/comments/" comment-id)))
          success (get-in response [:success])
          body (get-in response [:body])]
      (if success
        (fetch-comments post-id)
        (println "Error deleting comment:" (get-in response [:body]))))))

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

(defn render-comments [post-id]
  (let [comments (get-in @app-state [:comments post-id] [])
        container (create-element "div" {:class "comments-section mt-4"})]
    (if (empty? comments)
      (.appendChild container (create-element "p" {:class "has-text-grey is-size-7"} "No comments yet. Be the first to comment!"))
      (doseq [comment comments]
        (let [comment-card (create-element "div" {:class "box ml-4"})
              comment-header (create-element "div" {:class "comment-header"})
              comment-author (create-element "strong" nil (:author comment))
              comment-date (create-element "span" {:class "is-size-7 has-text-grey ml-2"}
                                         (str "(" (subs (:created_at comment) 0 10) ")"))
              comment-content (create-element "p" {:class "mt-2"} (:content comment))
              comment-actions (create-element "div" {:class "comment-actions mt-2"})
              delete-btn (create-element "button"
                                       {:class "button is-small is-danger is-outlined"
                                        :onclick #(do (delete-comment (:id comment) post-id))}
                                       "Delete")]
          (.appendChild comment-header comment-author)
          (.appendChild comment-header comment-date)
          (.appendChild comment-card comment-header)
          (.appendChild comment-card comment-content)
          (.appendChild comment-actions delete-btn)
          (.appendChild comment-card comment-actions)
          (.appendChild container comment-card))))

    ; Add comment form
    (let [form-container (create-element "div" {:class "comment-form mt-3"})
          form (create-element "form" {})
          content-state (atom "")
          author-state (atom "Anonymous")

          field-content (create-element "div" {:class "field"})
          label-content (create-element "label" {:class "label is-small"} "Add Comment:")
          control-content (create-element "div" {:class "control"})
          content-textarea (create-element "textarea"
                                         {:placeholder "Write your comment here..."
                                          :value @content-state
                                          :onchange #(reset! content-state (.. % -target -value))
                                          :class "textarea is-small"})

          field-author (create-element "div" {:class "field"})
          label-author (create-element "label" {:class "label is-small"} "Your Name:")
          control-author (create-element "div" {:class "control"})
          author-input (create-element "input"
                                     {:type "text"
                                      :placeholder "Your name (optional)"
                                      :value @author-state
                                      :onchange #(reset! author-state (.. % -target -value))
                                      :class "input is-small"})

          submit-btn (create-element "button"
                                   {:type "button"
                                    :class "button is-small is-primary mt-2"
                                    :onclick #(let [content-val (or (not-empty @content-state) "")
                                                   author-val (or (not-empty @author-state) "Anonymous")]
                                               (if (seq content-val)
                                                 (do (create-comment post-id {:content content-val :author author-val})
                                                     (reset! content-state "")
                                                     (reset! author-state "Anonymous"))
                                                 (js/alert "Comment content cannot be empty!")))}
                                   "Add Comment")]

      (set! (.-onchange content-textarea) #(reset! content-state (.. % -target -value)))
      (set! (.-onchange author-input) #(reset! author-state (.. % -target -value)))

      (.appendChild control-content content-textarea)
      (.appendChild field-content label-content)
      (.appendChild field-content control-content)
      (.appendChild form field-content)

      (.appendChild control-author author-input)
      (.appendChild field-author label-author)
      (.appendChild field-author control-author)
      (.appendChild form field-author)

      (.appendChild form submit-btn)
      (.appendChild form-container form)
      (.appendChild container form-container)
      container)))

(defn render-posts-list []
  (let [posts (:posts @app-state)
        container (create-element "div" {:class "container"})]
    (if (empty? posts)
      (.appendChild container (create-element "p" {:class "has-text-centered has-text-grey"} "No posts yet. Create your first post!"))
      (doseq [post posts]
        (let [post-card (create-element "div" {:class "card mb-4"})
              card-content (create-element "div" {:class "card-content"})
              media (create-element "div" {:class "media"})
              media-content (create-element "div" {:class "media-content"})
              title-p (create-element "p" {:class "title is-4"} (:title post))
              subtitle-p (create-element "p" {:class "subtitle is-6"}
                                       (str "By " (:author post) " on " (subs (:created_at post) 0 10)))
              content-div (create-element "div" {:class "content"})
              content-p (create-element "p" nil (let [content (:content post)
                                                     excerpt (subs content 0 (min 100 (count content)))]
                                                 (if (> (count content) 100)
                                                   (str excerpt "...")
                                                   excerpt)))
              footer (create-element "footer" {:class "card-footer"})
              edit-btn (create-element "a"
                                     {:class "card-footer-item"
                                      :onclick #(do (swap! app-state assoc :current-post post)
                                                   (render-app))}
                                     "Edit")
              delete-btn (create-element "a"
                                       {:class "card-footer-item has-text-danger"
                                        :onclick #(do (delete-post (:id post)))}
                                       "Delete")
              show-comments-btn (create-element "a"
                                              {:class "card-footer-item"
                                               :onclick #(do (swap! app-state assoc-in [:posts-showing-comments (:id post)] true)
                                                            (fetch-comments (:id post))
                                                            (render-app))}
                                              "Show Comments")
              hide-comments-btn (create-element "a"
                                              {:class "card-footer-item"
                                               :style (when-not (get-in @app-state [:posts-showing-comments (:id post)]) {:display "none"})
                                               :onclick #(do (swap! app-state assoc-in [:posts-showing-comments (:id post)] false)
                                                            (render-app))}
                                              "Hide Comments")
              comments-section (when (get-in @app-state [:posts-showing-comments (:id post)])
                               (render-comments (:id post)))]
          (.appendChild media-content title-p)
          (.appendChild media-content subtitle-p)
          (.appendChild media media-content)
          (.appendChild card-content media)
          (.appendChild content-div content-p)
          (.appendChild card-content content-div)
          (.appendChild post-card card-content)
          (.appendChild footer edit-btn)
          (.appendChild footer delete-btn)
          (.appendChild footer show-comments-btn)
          (.appendChild footer hide-comments-btn)
          (.appendChild post-card footer)
          (when comments-section
            (.appendChild post-card comments-section))
          (.appendChild container post-card))))
    container))

(defn render-post-form [current-post]
  (let [is-edit (and current-post (:id current-post))
        form-div (create-element "div" {:class "container"})
        title-state (atom (or (:title current-post) ""))
        content-state (atom (or (:content current-post) ""))
        author-state (atom (or (:author current-post) "Anonymous"))

        form-section (create-element "section" {:class "section"})
        form-box (create-element "div" {:class "box"})
        title (create-element "h2" {:class "title is-3"} (str (if is-edit "Edit" "Create New") " Post - edu-blog"))

        field-title (create-element "div" {:class "field"})
        label-title (create-element "label" {:class "label"} "Post Title:")
        control-title (create-element "div" {:class "control"})
        title-input (create-element "input"
                                  {:type "text"
                                   :placeholder "Post Title"
                                   :value @title-state
                                   :onchange #(reset! title-state (.. % -target -value))
                                   :class "input"})

        field-content (create-element "div" {:class "field"})
        label-content (create-element "label" {:class "label"} "Post Content:")
        control-content (create-element "div" {:class "control"})
        content-textarea (create-element "textarea"
                                       {:placeholder "Post Content"
                                        :value @content-state
                                        :onchange #(reset! content-state (.. % -target -value))
                                        :class "textarea"})

        field-author (create-element "div" {:class "field"})
        label-author (create-element "label" {:class "label"} "Author Name:")
        control-author (create-element "div" {:class "control"})
        author-input (create-element "input"
                                   {:type "text"
                                    :placeholder "Author Name"
                                    :value @author-state
                                    :onchange #(reset! author-state (.. % -target -value))
                                    :class "input"})

        field-actions (create-element "div" {:class "field is-grouped"})
        control-actions (create-element "div" {:class "control"})
        submit-btn (create-element "button"
                                 {:onclick #(if is-edit
                                              (update-post (:id current-post) {:title @title-state :content @content-state :author @author-state})
                                              (create-post {:title @title-state :content @content-state :author @author-state}))
                                  :class "button is-primary"}
                                 (if is-edit "Update Post" "Create Post"))
        control-cancel (create-element "div" {:class "control"})
        cancel-btn (if is-edit
                     (create-element "button"
                                   {:onclick #(do (swap! app-state assoc :current-post nil)
                                                 (render-app))
                                    :class "button is-light"}
                                   "Cancel")
                     nil)]

    ; Add event listeners to update state when inputs change
    (set! (.-onchange title-input) #(reset! title-state (.. % -target -value)))
    (set! (.-onchange content-textarea) #(reset! content-state (.. % -target -value)))
    (set! (.-onchange author-input) #(reset! author-state (.. % -target -value)))

    (.appendChild form-box title)
    (.appendChild control-title title-input)
    (.appendChild field-title label-title)
    (.appendChild field-title control-title)
    (.appendChild form-box field-title)

    (.appendChild control-content content-textarea)
    (.appendChild field-content label-content)
    (.appendChild field-content control-content)
    (.appendChild form-box field-content)

    (.appendChild control-author author-input)
    (.appendChild field-author label-author)
    (.appendChild field-author control-author)
    (.appendChild form-box field-author)

    (.appendChild control-actions submit-btn)
    (.appendChild field-actions control-actions)
    (when cancel-btn
      (.appendChild control-cancel cancel-btn)
      (.appendChild field-actions control-cancel))
    (.appendChild form-box field-actions)
    (.appendChild form-section form-box)
    (.appendChild form-div form-section)
    form-div))

(defn render-app []
  (let [app-container (.getElementById js/document "app")
        current-post (:current-post @app-state)
        loading (:loading @app-state)

        hero (create-element "section" {:class "hero is-primary"})
        hero-body (create-element "div" {:class "hero-body"})
        container (create-element "div" {:class "container"})
        title (create-element "h1" {:class "title"} "edu-blog")

        section (create-element "section" {:class "section"})
        content-container (create-element "div" {:class "container"})
        columns (create-element "div" {:class "columns"})
        column (create-element "div" {:class "column is-three-quarters"})

        footer (create-element "footer" {:class "footer"}
                        (create-element "div" {:class "content has-text-centered"}
                          (create-element "p" nil "edu-blog")))]

    ; Clear the container
    (set! (.-innerHTML app-container) "")

    ; Build header
    (.appendChild hero-body container)
    (.appendChild container title)
    (.appendChild hero hero-body)
    (.appendChild app-container hero)

    ; Add main content based on state
    (if loading
      (let [notification (create-element "div" {:class "notification is-info"})
            loader (create-element "p" nil "Loading posts...")]
        (.appendChild notification loader)
        (.appendChild column notification))
      (if current-post
        (.appendChild column (render-post-form current-post))
        (.appendChild column (render-posts-list))))

    ; Add actions for creating new post if not editing
    (when-not current-post
      (let [button-div (create-element "div" {:class "field is-grouped is-grouped-centered"})
            create-btn (create-element "button"
                                     {:onclick #(do (swap! app-state assoc :current-post {})
                                                   (render-app))
                                      :class "button is-success is-large"}
                                     "Create New Post")]
        (.appendChild button-div create-btn)
        (.appendChild column button-div)))

    (.appendChild columns column)
    (.appendChild content-container columns)
    (.appendChild section content-container)
    (.appendChild app-container section)

    ; Add footer
    (.appendChild app-container footer)))

(defn ^:export init []
  (fetch-posts)
  ; Add a watcher to re-render when app-state changes
  (add-watch app-state :render-watcher
    (fn [_ _ _ _]
      (render-app)))
  ; Initial render
  (render-app))